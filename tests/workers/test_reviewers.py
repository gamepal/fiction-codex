from pathlib import Path

from fiction_codex.models.reviews import ReviewIssue, ReviewReport, ReviewStatus
from fiction_codex.paths import TaskPaths
from fiction_codex.workers.reviser import choose_revision_mode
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


def test_choose_revision_mode_returns_batch_rewrite_for_continuity_failure() -> None:
    report = ReviewReport(
        kind="continuity",
        batch_label="ch01-03",
        status=ReviewStatus.FAIL,
        issues=[ReviewIssue(code="timeline-conflict", message="Order mismatch")],
    )
    assert choose_revision_mode(report) == "rewrite-batch"
