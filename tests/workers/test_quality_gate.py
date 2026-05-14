from pathlib import Path

from fiction_codex.models.reviews import ReviewStatus
from fiction_codex.paths import TaskPaths
from fiction_codex.workers.quality_gate import run_quality_gate


def test_quality_gate_passes_clean_chapter(tmp_path: Path) -> None:
    paths = TaskPaths.from_root(tmp_path / "task")
    paths.ensure_dirs()
    paths.chapter_path(1).write_text("第一章\n这是干净的中文正文。\n", encoding="utf-8")

    report = run_quality_gate(task_paths=paths, batch_id=1, chapter_numbers=[1])

    assert report.status == ReviewStatus.PASS
    assert report.score == 100
    assert (paths.quality_dir / "quality_report_batch_001.json").exists()


def test_quality_gate_fails_english_leak(tmp_path: Path) -> None:
    paths = TaskPaths.from_root(tmp_path / "task")
    paths.ensure_dirs()
    paths.chapter_path(1).write_text("第一章\nhello world\n", encoding="utf-8")

    report = run_quality_gate(task_paths=paths, batch_id=1, chapter_numbers=[1])

    assert report.status == ReviewStatus.FAIL
    assert report.issues[0].code == "english-leak"


def test_quality_gate_warns_on_banned_phrase(tmp_path: Path) -> None:
    paths = TaskPaths.from_root(tmp_path / "task")
    paths.ensure_dirs()
    paths.chapter_path(1).write_text("第一章\n空气仿佛凝固。\n", encoding="utf-8")

    report = run_quality_gate(task_paths=paths, batch_id=1, chapter_numbers=[1])

    assert report.status == ReviewStatus.WARN
    assert report.issues[0].code == "banned-phrase"


def test_quality_gate_fails_missing_chapter(tmp_path: Path) -> None:
    paths = TaskPaths.from_root(tmp_path / "task")
    paths.ensure_dirs()

    report = run_quality_gate(task_paths=paths, batch_id=1, chapter_numbers=[1])

    assert report.status == ReviewStatus.FAIL
    assert report.issues[0].code == "missing-chapter"


def test_quality_gate_warns_on_dash_density(tmp_path: Path) -> None:
    paths = TaskPaths.from_root(tmp_path / "task")
    paths.ensure_dirs()
    paths.chapter_path(1).write_text("第一章\n" + "——" * 6, encoding="utf-8")

    report = run_quality_gate(task_paths=paths, batch_id=1, chapter_numbers=[1])

    assert report.status == ReviewStatus.WARN
    assert report.issues[0].code == "dash-density"


def test_quality_gate_fails_chapter_below_min_chars(tmp_path: Path) -> None:
    paths = TaskPaths.from_root(tmp_path / "task")
    paths.ensure_dirs()
    paths.chapter_path(1).write_text("短" * 1099, encoding="utf-8")

    report = run_quality_gate(
        task_paths=paths,
        batch_id=1,
        chapter_numbers=[1],
        chapter_min_chars=1100,
        chapter_max_chars=2500,
    )

    assert report.status == ReviewStatus.FAIL
    assert report.issues[0].code == "chapter-too-short"


def test_quality_gate_warns_chapter_above_max_chars(tmp_path: Path) -> None:
    paths = TaskPaths.from_root(tmp_path / "task")
    paths.ensure_dirs()
    paths.chapter_path(1).write_text("长" * 2501, encoding="utf-8")

    report = run_quality_gate(
        task_paths=paths,
        batch_id=1,
        chapter_numbers=[1],
        chapter_min_chars=1100,
        chapter_max_chars=2500,
    )

    assert report.status == ReviewStatus.WARN
    assert report.issues[0].code == "chapter-too-long"
