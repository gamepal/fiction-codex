from pathlib import Path

from fiction_codex.paths import TaskPaths
from fiction_codex.workers.planner import build_plan_bundle


def test_build_plan_bundle_writes_plan_and_outlines(tmp_path: Path) -> None:
    task_paths = TaskPaths.from_root(tmp_path / "task")
    task_paths.ensure_dirs()
    task_paths.documents_dir.joinpath("source.characters.md").write_text("# characters", encoding="utf-8")
    task_paths.documents_dir.joinpath("source.chapter_summaries.md").write_text("# summaries", encoding="utf-8")

    build_plan_bundle(book_title="修罗剑神", task_paths=task_paths)

    assert task_paths.root.joinpath("plan.md").exists()
    assert task_paths.root.joinpath("修罗剑神.outline.md").exists()
    assert task_paths.root.joinpath("修罗剑神.outline_vol1.md").exists()
    assert task_paths.documents_dir.joinpath("style_rules.md").exists()
    assert task_paths.documents_dir.joinpath("chapter_contracts.json").exists()
