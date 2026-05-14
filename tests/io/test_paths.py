from pathlib import Path

from fiction_codex.paths import TaskPaths


def test_task_paths_create_prd_directories(tmp_path: Path) -> None:
    paths = TaskPaths.from_root(tmp_path / "task")
    paths.ensure_dirs()

    assert paths.root.exists()
    assert paths.state_dir.exists()
    assert paths.research_dir.exists()
    assert paths.documents_dir.exists()
    assert paths.tracking_dir.exists()
    assert paths.chapters_dir.exists()
    assert paths.quality_dir.exists()
    assert paths.logs_dir.exists()


def test_task_paths_expose_canonical_files(tmp_path: Path) -> None:
    paths = TaskPaths.from_root(tmp_path / "task")

    assert paths.config_path == tmp_path / "task" / "config.json"
    assert paths.pipeline_state_path == tmp_path / "task" / "state" / "pipeline_state.json"
    assert paths.completed_chapters_path == tmp_path / "task" / "state" / "completed_chapters.json"
    assert paths.batch_state_path == tmp_path / "task" / "state" / "batch_state.json"
    assert paths.original_source_path == tmp_path / "task" / "research" / "source.original.txt"
    assert paths.cleaned_source_path == tmp_path / "task" / "research" / "source.cleaned.txt"
    assert paths.source_index_path == tmp_path / "task" / "research" / "source_index.json"
    assert paths.final_text_path == tmp_path / "task" / "novel_final.txt"
    assert paths.chapter_path(1).name == "chapter_001.txt"
    assert paths.handoff_path(1).name == "handoff_batch_001.md"
