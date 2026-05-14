from pathlib import Path

import pytest

from fiction_codex.io.files import read_json, write_json
from fiction_codex.models.pipeline import ChapterStatus, TaskConfig
from fiction_codex.paths import TaskPaths
from fiction_codex.workers.assembly import assemble_final_text, validate_final_state


def _complete_project(
    paths: TaskPaths,
    *,
    status: ChapterStatus = ChapterStatus.ARCHIVED,
) -> None:
    chapter_body = "正文" * 600
    write_json(
        paths.completed_chapters_path,
        {
            "chapters": [
                {
                    "chapter_number": chapter,
                    "title": f"Chapter {chapter:03d}",
                    "status": status.value,
                    "deps": [] if chapter == 1 else [chapter - 1],
                    "actual_chars": len(chapter_body),
                    "needs_human_review": status == ChapterStatus.NEEDS_HUMAN_REVIEW,
                }
                for chapter in range(1, 61)
            ]
        },
    )
    write_json(
        paths.rhythm_log_path,
        {
            "chapters": [
                {
                    "chapter_number": chapter,
                    "batch": ((chapter - 1) // 2) + 1,
                    "status": status.value,
                    "actual_chars": len(chapter_body),
                }
                for chapter in range(1, 61)
            ]
        },
    )
    write_json(paths.documents_dir / "foreshadowing_registry.json", {"items": []})
    for chapter in range(1, 61):
        paths.chapter_path(chapter).write_text(chapter_body, encoding="utf-8")


def test_validate_final_state_rejects_incomplete_project(tmp_path: Path) -> None:
    paths = TaskPaths.from_root(tmp_path / "task")
    paths.ensure_dirs()
    write_json(paths.completed_chapters_path, {"chapters": []})
    write_json(paths.rhythm_log_path, {"chapters": []})

    with pytest.raises(RuntimeError, match="Expected 60 completed chapters"):
        validate_final_state(task_paths=paths, chapter_target=60)


def test_validate_final_state_rejects_dangling_foreshadowing(tmp_path: Path) -> None:
    paths = TaskPaths.from_root(tmp_path / "task")
    paths.ensure_dirs()
    _complete_project(paths)
    write_json(
        paths.documents_dir / "foreshadowing_registry.json",
        {"items": [{"id": "seed-1", "status": "DANGLING"}]},
    )

    with pytest.raises(RuntimeError, match="Dangling foreshadowing"):
        validate_final_state(task_paths=paths, chapter_target=60)


def test_validate_final_state_rejects_open_foreshadowing(tmp_path: Path) -> None:
    paths = TaskPaths.from_root(tmp_path / "task")
    paths.ensure_dirs()
    _complete_project(paths)
    write_json(
        paths.documents_dir / "foreshadowing_registry.json",
        {"items": [{"id": "seed-1", "status": "OPEN"}]},
    )

    with pytest.raises(RuntimeError, match="Unclosed foreshadowing"):
        validate_final_state(task_paths=paths, chapter_target=60)


def test_validate_final_state_accepts_human_review_chapters(tmp_path: Path) -> None:
    paths = TaskPaths.from_root(tmp_path / "task")
    paths.ensure_dirs()
    _complete_project(paths, status=ChapterStatus.NEEDS_HUMAN_REVIEW)

    validate_final_state(task_paths=paths, chapter_target=60)


def test_validate_final_state_rejects_incomplete_rhythm_entries(tmp_path: Path) -> None:
    paths = TaskPaths.from_root(tmp_path / "task")
    paths.ensure_dirs()
    _complete_project(paths)
    write_json(
        paths.rhythm_log_path,
        {"chapters": [{"chapter_number": chapter} for chapter in range(1, 61)]},
    )

    with pytest.raises(RuntimeError, match="Rhythm entry missing required fields"):
        validate_final_state(task_paths=paths, chapter_target=60)


def test_assembly_writes_novel_final_with_60_separators(tmp_path: Path) -> None:
    paths = TaskPaths.from_root(tmp_path / "task")
    paths.ensure_dirs()
    config = TaskConfig(task_dir=str(paths.root), source_txt="source.txt", book_title="演示小说")
    _complete_project(paths)

    output = assemble_final_text(config=config, task_paths=paths)

    text = output.read_text(encoding="utf-8")
    assert output == paths.final_text_path
    assert text.count("===== Chapter") == 60
    validation = read_json(paths.quality_dir / "final_validation.json")
    assert validation["chapter_count"] == 60
    assert validation["char_count_status"] == "PASS"
    assert validation["char_count"] == len(text)


def test_assembly_rejects_final_text_below_target_range(tmp_path: Path) -> None:
    paths = TaskPaths.from_root(tmp_path / "task")
    paths.ensure_dirs()
    config = TaskConfig(task_dir=str(paths.root), source_txt="source.txt", book_title="演示小说")
    _complete_project(paths)
    for chapter in range(1, 61):
        paths.chapter_path(chapter).write_text("短章\n", encoding="utf-8")

    with pytest.raises(RuntimeError, match="Final char count outside target range"):
        assemble_final_text(config=config, task_paths=paths)
