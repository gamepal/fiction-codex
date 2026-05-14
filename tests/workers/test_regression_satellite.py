from pathlib import Path

import pytest

from fiction_codex.io.files import read_json, write_json
from fiction_codex.models.pipeline import ChapterRecord, ChapterStatus
from fiction_codex.models.reviews import RegressionReport, ReviewStatus
from fiction_codex.paths import TaskPaths
from fiction_codex.workers.handoff import write_handoff
from fiction_codex.workers.regression import run_regression
from fiction_codex.workers.satellite import update_satellites


def _seed_state(paths: TaskPaths) -> None:
    write_json(
        paths.completed_chapters_path,
        {
            "chapters": [
                {
                    "chapter_number": chapter,
                    "title": f"第{chapter:03d}章",
                    "status": ChapterStatus.REVIEWING.value,
                    "deps": [] if chapter == 1 else [chapter - 1],
                    "actual_chars": 20,
                    "needs_human_review": False,
                }
                for chapter in range(1, 61)
            ]
        },
    )
    write_json(paths.rhythm_log_path, {"chapters": []})


def test_regression_passes_when_chapters_and_deps_exist(tmp_path: Path) -> None:
    paths = TaskPaths.from_root(tmp_path / "task")
    paths.ensure_dirs()
    _seed_state(paths)
    paths.chapter_path(1).write_text("第一章\n正文", encoding="utf-8")
    paths.chapter_path(2).write_text("第二章\n正文", encoding="utf-8")

    report = run_regression(task_paths=paths, batch_id=1, chapter_numbers=[1, 2])

    assert report.status == ReviewStatus.PASS
    assert report.l1_passed is True
    assert report.l2_passed is True
    assert report.l3_passed is True
    assert (paths.quality_dir / "regression_batch_001.json").exists()
    persisted = read_json(paths.quality_dir / "regression_batch_001.json")
    RegressionReport.model_validate(persisted)


def test_regression_fails_when_dependency_points_forward(tmp_path: Path) -> None:
    paths = TaskPaths.from_root(tmp_path / "task")
    paths.ensure_dirs()
    _seed_state(paths)
    paths.chapter_path(2).write_text("第二章\n正文", encoding="utf-8")
    state = read_json(paths.completed_chapters_path)
    state["chapters"][1]["deps"] = [3]
    write_json(paths.completed_chapters_path, state)

    report = run_regression(task_paths=paths, batch_id=1, chapter_numbers=[2])

    assert report.status == ReviewStatus.FAIL
    assert report.l2_passed is False
    assert report.failed_checks[0].code == "forward-dependency"


def test_regression_fails_when_deps_container_is_malformed(tmp_path: Path) -> None:
    paths = TaskPaths.from_root(tmp_path / "task")
    paths.ensure_dirs()
    _seed_state(paths)
    paths.chapter_path(1).write_text("chapter 1\nbody", encoding="utf-8")
    state = read_json(paths.completed_chapters_path)
    state["chapters"][0]["deps"] = None
    write_json(paths.completed_chapters_path, state)

    report = run_regression(task_paths=paths, batch_id=1, chapter_numbers=[1])

    assert report.status == ReviewStatus.FAIL
    assert report.l2_passed is False
    assert "l2-invalid-deps" in [issue.code for issue in report.failed_checks]
    assert (paths.quality_dir / "regression_batch_001.json").exists()


def test_regression_fails_when_canonical_chapter_file_missing(tmp_path: Path) -> None:
    paths = TaskPaths.from_root(tmp_path / "task")
    paths.ensure_dirs()
    write_json(
        paths.completed_chapters_path,
        {
            "chapters": [
                {
                    "chapter_number": 1,
                    "title": "chapter 1",
                    "status": ChapterStatus.REVIEWING.value,
                    "deps": [],
                    "actual_chars": 20,
                    "needs_human_review": False,
                }
            ]
        },
    )
    write_json(paths.rhythm_log_path, {"chapters": []})

    report = run_regression(task_paths=paths, batch_id=1, chapter_numbers=[1])

    assert report.status == ReviewStatus.FAIL
    assert report.l1_passed is False
    assert "l1-missing-file" in [issue.code for issue in report.failed_checks]
    assert (paths.quality_dir / "regression_batch_001.json").exists()


def test_regression_fails_when_current_chapter_missing_from_state(tmp_path: Path) -> None:
    paths = TaskPaths.from_root(tmp_path / "task")
    paths.ensure_dirs()
    write_json(
        paths.completed_chapters_path,
        {
            "chapters": [
                {
                    "chapter_number": 1,
                    "title": "chapter 1",
                    "status": ChapterStatus.REVIEWING.value,
                    "deps": [],
                    "actual_chars": 20,
                    "needs_human_review": False,
                }
            ]
        },
    )
    write_json(paths.rhythm_log_path, {"chapters": []})
    paths.chapter_path(2).write_text("chapter 2\nbody", encoding="utf-8")

    report = run_regression(task_paths=paths, batch_id=1, chapter_numbers=[2])

    assert report.status == ReviewStatus.FAIL
    assert report.l2_passed is False
    assert report.l3_passed is False
    assert "l3-missing-state" in [issue.code for issue in report.failed_checks]
    assert (paths.quality_dir / "regression_batch_001.json").exists()


def test_satellite_update_archives_chapters_and_appends_rhythm(tmp_path: Path) -> None:
    paths = TaskPaths.from_root(tmp_path / "task")
    paths.ensure_dirs()
    _seed_state(paths)
    paths.chapter_path(1).write_text("第一章\n正文", encoding="utf-8")

    report = update_satellites(
        task_paths=paths,
        batch_id=1,
        chapter_numbers=[1],
        needs_human_review=False,
    )

    state = read_json(paths.completed_chapters_path)
    rhythm = read_json(paths.rhythm_log_path)
    assert report.status == ReviewStatus.PASS
    assert state["chapters"][0]["status"] == ChapterStatus.ARCHIVED.value
    assert state["chapters"][0]["actual_chars"] == len("第一章\n正文")
    ChapterRecord.model_validate(state["chapters"][0])
    assert rhythm["chapters"][0]["chapter_number"] == 1
    assert (paths.quality_dir / "satellite_review_batch_001.json").exists()


def test_satellite_update_marks_human_review(tmp_path: Path) -> None:
    paths = TaskPaths.from_root(tmp_path / "task")
    paths.ensure_dirs()
    _seed_state(paths)
    paths.chapter_path(1).write_text("第一章\n正文", encoding="utf-8")

    update_satellites(
        task_paths=paths,
        batch_id=1,
        chapter_numbers=[1],
        needs_human_review=True,
    )

    state = read_json(paths.completed_chapters_path)
    assert state["chapters"][0]["status"] == ChapterStatus.NEEDS_HUMAN_REVIEW.value
    assert state["chapters"][0]["needs_human_review"] is True


def test_satellite_update_fails_when_chapter_state_missing(tmp_path: Path) -> None:
    paths = TaskPaths.from_root(tmp_path / "task")
    paths.ensure_dirs()
    write_json(
        paths.completed_chapters_path,
        {
            "chapters": [
                {
                    "chapter_number": 1,
                    "title": "chapter 1",
                    "status": ChapterStatus.REVIEWING.value,
                    "deps": [],
                    "actual_chars": 20,
                    "needs_human_review": False,
                }
            ]
        },
    )
    write_json(paths.rhythm_log_path, {"chapters": []})
    paths.chapter_path(2).write_text("chapter 2\nbody", encoding="utf-8")

    with pytest.raises(RuntimeError, match="Missing chapter state: 002"):
        update_satellites(
            task_paths=paths,
            batch_id=1,
            chapter_numbers=[2],
            needs_human_review=False,
        )

    assert not (paths.quality_dir / "satellite_review_batch_001.json").exists()


def test_satellite_update_fails_when_chapter_file_missing_without_mutation(tmp_path: Path) -> None:
    paths = TaskPaths.from_root(tmp_path / "task")
    paths.ensure_dirs()
    _seed_state(paths)

    with pytest.raises(RuntimeError, match="Missing chapter file: 001"):
        update_satellites(
            task_paths=paths,
            batch_id=1,
            chapter_numbers=[1],
            needs_human_review=False,
        )

    state = read_json(paths.completed_chapters_path)
    assert state["chapters"][0]["status"] == ChapterStatus.REVIEWING.value
    assert state["chapters"][0]["actual_chars"] == 20
    assert not (paths.quality_dir / "satellite_review_batch_001.json").exists()


def test_satellite_update_validates_chapter_record_before_pass_report(tmp_path: Path) -> None:
    paths = TaskPaths.from_root(tmp_path / "task")
    paths.ensure_dirs()
    _seed_state(paths)
    paths.chapter_path(1).write_text("chapter 1\nbody", encoding="utf-8")
    state = read_json(paths.completed_chapters_path)
    state["chapters"][0]["deps"] = None
    write_json(paths.completed_chapters_path, state)

    with pytest.raises(RuntimeError, match="Invalid chapter state: 001"):
        update_satellites(
            task_paths=paths,
            batch_id=1,
            chapter_numbers=[1],
            needs_human_review=False,
        )

    state = read_json(paths.completed_chapters_path)
    assert state["chapters"][0]["status"] == ChapterStatus.REVIEWING.value
    assert not (paths.quality_dir / "satellite_review_batch_001.json").exists()


def test_write_handoff_creates_bounded_summary(tmp_path: Path) -> None:
    paths = TaskPaths.from_root(tmp_path / "task")
    paths.ensure_dirs()

    path = write_handoff(task_paths=paths, batch_id=1, chapter_numbers=[1, 2], token_limit=800)

    text = path.read_text(encoding="utf-8")
    assert "角色弧 delta" in text
    assert "Chapters: 1, 2" in text
    assert len(text.split()) < 800
