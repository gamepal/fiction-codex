from pathlib import Path

import pytest

from fiction_codex.paths import TaskPaths
from fiction_codex.workers.review_continuity import review_continuity_batch
from fiction_codex.workers.review_mechanical import review_mechanical_batch
from fiction_codex.workers.review_style import review_style_batch


def test_review_mechanical_batch_flags_english_leak(tmp_path: Path) -> None:
    task_paths = TaskPaths.from_root(tmp_path / "task")
    task_paths.ensure_dirs()
    chapter_path = task_paths.chapters_dir / "修罗剑神.ch01.md"
    chapter_path.write_text("---\nstatus: draft\n---\n\nhello world\n", encoding="utf-8")

    report = review_mechanical_batch(task_paths=task_paths, chapter_numbers=[1])

    assert report.status.value == "fail"
    assert report.issues[0].code == "english-leak"
    assert task_paths.quality_dir.joinpath("quality_report_ch01-01.json").exists()


def test_review_style_batch_persists_json_artifact(tmp_path: Path) -> None:
    task_paths = TaskPaths.from_root(tmp_path / "task")
    task_paths.ensure_dirs()

    report = review_style_batch(task_paths=task_paths, chapter_numbers=[1])

    assert report.status.value == "pass"
    assert report.score == 85
    assert task_paths.quality_dir.joinpath("style_review_ch01-01.json").exists()


def test_review_continuity_batch_persists_json_artifact(tmp_path: Path) -> None:
    task_paths = TaskPaths.from_root(tmp_path / "task")
    task_paths.ensure_dirs()

    report = review_continuity_batch(task_paths=task_paths, chapter_numbers=[1])

    assert report.status.value == "pass"
    assert report.score == 90
    assert task_paths.quality_dir.joinpath("continuity_review_ch01-01.json").exists()


@pytest.mark.parametrize(
    ("reviewer", "artifact_name"),
    [
        (review_mechanical_batch, "quality_report_ch01-02.json"),
        (review_style_batch, "style_review_ch01-02.json"),
        (review_continuity_batch, "continuity_review_ch01-02.json"),
    ],
)
def test_reviewers_normalize_batch_label_from_unsorted_input(
    tmp_path: Path,
    reviewer,
    artifact_name: str,
) -> None:
    task_paths = TaskPaths.from_root(tmp_path / "task")
    task_paths.ensure_dirs()
    for number in (1, 2):
        chapter_path = task_paths.chapters_dir / f"修罗剑神.ch{number:02d}.md"
        chapter_path.write_text("---\nstatus: draft\n---\n\n纯中文内容\n", encoding="utf-8")

    report = reviewer(task_paths=task_paths, chapter_numbers=[2, 1, 2])

    assert report.batch_label == "ch01-02"
    assert task_paths.quality_dir.joinpath(artifact_name).exists()


@pytest.mark.parametrize("reviewer", [review_mechanical_batch, review_style_batch, review_continuity_batch])
def test_reviewers_reject_empty_chapter_numbers(tmp_path: Path, reviewer) -> None:
    task_paths = TaskPaths.from_root(tmp_path / "task")
    task_paths.ensure_dirs()

    with pytest.raises(ValueError, match="chapter_numbers must not be empty"):
        reviewer(task_paths=task_paths, chapter_numbers=[])


def test_review_mechanical_batch_requires_matching_chapter_file(tmp_path: Path) -> None:
    task_paths = TaskPaths.from_root(tmp_path / "task")
    task_paths.ensure_dirs()

    with pytest.raises(ValueError, match=r"Missing chapter file for ch01"):
        review_mechanical_batch(task_paths=task_paths, chapter_numbers=[1])


def test_review_mechanical_batch_rejects_ambiguous_chapter_file_matches(tmp_path: Path) -> None:
    task_paths = TaskPaths.from_root(tmp_path / "task")
    task_paths.ensure_dirs()
    for prefix in ("修罗剑神", "修罗剑神-副本"):
        chapter_path = task_paths.chapters_dir / f"{prefix}.ch01.md"
        chapter_path.write_text("---\nstatus: draft\n---\n\n纯中文内容\n", encoding="utf-8")

    with pytest.raises(ValueError, match=r"Ambiguous chapter file for ch01"):
        review_mechanical_batch(task_paths=task_paths, chapter_numbers=[1])
