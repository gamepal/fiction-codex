from pathlib import Path

from fiction_codex.paths import TaskPaths


def test_task_paths_create_standard_tree(tmp_path: Path) -> None:
    task_paths = TaskPaths.from_root(tmp_path / "修罗剑神")
    task_paths.ensure_dirs()

    assert task_paths.documents_dir.is_dir()
    assert task_paths.research_dir.is_dir()
    assert task_paths.chapters_dir.is_dir()
    assert task_paths.quality_dir.is_dir()
    assert task_paths.assembly_dir.is_dir()
    assert task_paths.logs_dir.is_dir()
