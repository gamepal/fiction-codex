from pathlib import Path

from fiction_codex.paths import TaskPaths
from fiction_codex.workers.review_mechanical import review_mechanical_batch


def test_review_mechanical_batch_flags_english_leak(tmp_path: Path) -> None:
    task_paths = TaskPaths.from_root(tmp_path / "task")
    task_paths.ensure_dirs()
    chapter_path = task_paths.chapters_dir / "修罗剑神.ch01.md"
    chapter_path.write_text("---\nstatus: draft\n---\n\nhello world\n", encoding="utf-8")

    report = review_mechanical_batch(task_paths=task_paths, chapter_numbers=[1])

    assert report.status.value == "fail"
    assert report.issues[0].code == "english-leak"
    assert task_paths.quality_dir.joinpath("quality_report_ch01-01.json").exists()
