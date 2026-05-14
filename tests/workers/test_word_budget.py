from pathlib import Path

from fiction_codex.io.files import read_json, write_json
from fiction_codex.models.pipeline import ChapterStatus, TaskConfig
from fiction_codex.paths import TaskPaths
from fiction_codex.workers.word_budget import (
    allocate_chapter_targets,
    rebalance_remaining_targets,
    resolved_target_total_chars,
)


def _config(tmp_path: Path, *, chapter_target: int = 60) -> TaskConfig:
    return TaskConfig(
        task_dir=str(tmp_path / "task"),
        source_txt="source.txt",
        book_title="演示小说",
        chapter_target=chapter_target,
        target_min_chars=chapter_target * 1100,
        target_max_chars=chapter_target * 2500,
        target_total_chars=chapter_target * 1500,
    )


def test_allocate_chapter_targets_keeps_all_chapters_inside_bounds(tmp_path: Path) -> None:
    config = _config(tmp_path)

    targets = allocate_chapter_targets(config)

    assert len(targets) == 60
    assert min(targets.values()) >= 1100
    assert max(targets.values()) <= 2500
    assert 70_000 <= sum(targets.values()) <= 150_000
    assert sum(targets.values()) == resolved_target_total_chars(config)


def test_rebalance_remaining_targets_compensates_for_short_actuals(tmp_path: Path) -> None:
    paths = TaskPaths.from_root(tmp_path / "task")
    paths.ensure_dirs()
    config = _config(tmp_path, chapter_target=4)
    write_json(
        paths.completed_chapters_path,
        {
            "chapters": [
                {
                    "chapter_number": 1,
                    "status": ChapterStatus.ARCHIVED.value,
                    "target_chars": 1500,
                    "actual_chars": 1100,
                },
                {
                    "chapter_number": 2,
                    "status": ChapterStatus.ARCHIVED.value,
                    "target_chars": 1500,
                    "actual_chars": 1100,
                },
                {
                    "chapter_number": 3,
                    "status": ChapterStatus.PLANNED.value,
                    "target_chars": 1500,
                },
                {
                    "chapter_number": 4,
                    "status": ChapterStatus.PLANNED.value,
                    "target_chars": 1500,
                },
            ]
        },
    )

    result = rebalance_remaining_targets(config=config, task_paths=paths)

    assert result.possible is True
    state = read_json(paths.completed_chapters_path)
    remaining = [
        chapter
        for chapter in state["chapters"]
        if chapter["chapter_number"] in (3, 4)
    ]
    assert [chapter["target_chars"] for chapter in remaining] == [1900, 1900]


def test_rebalance_reports_impossible_budget(tmp_path: Path) -> None:
    paths = TaskPaths.from_root(tmp_path / "task")
    paths.ensure_dirs()
    config = TaskConfig(
        task_dir=str(paths.root),
        source_txt="source.txt",
        book_title="演示小说",
        chapter_target=2,
        target_min_chars=3000,
        target_max_chars=5000,
        chapter_min_chars=1100,
        chapter_max_chars=2500,
        target_total_chars=5000,
    )
    write_json(
        paths.completed_chapters_path,
        {
            "chapters": [
                {
                    "chapter_number": 1,
                    "status": ChapterStatus.ARCHIVED.value,
                    "target_chars": 2500,
                    "actual_chars": 100,
                },
                {
                    "chapter_number": 2,
                    "status": ChapterStatus.PLANNED.value,
                    "target_chars": 2500,
                },
            ]
        },
    )

    result = rebalance_remaining_targets(config=config, task_paths=paths)

    assert result.possible is False
    assert "cannot reach target" in result.reason
