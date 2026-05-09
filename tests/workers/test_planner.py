import json
from pathlib import Path

from fiction_codex.paths import TaskPaths
from fiction_codex.workers.constraints import CHAPTER_CONTRACTS_FILENAME, REVIEW_RUBRICS_FILENAME, STYLE_RULES_FILENAME
from fiction_codex.workers.extractor import extract_assets
from fiction_codex.workers.planner import build_plan_bundle


def test_build_plan_bundle_writes_plan_and_outlines(tmp_path: Path) -> None:
    task_paths = TaskPaths.from_root(tmp_path / "task")
    task_paths.ensure_dirs()
    task_paths.documents_dir.joinpath("source.characters.md").write_text("# characters", encoding="utf-8")
    task_paths.documents_dir.joinpath("source.chapter_summaries.md").write_text("# summaries", encoding="utf-8")

    build_plan_bundle(book_title="淇綏鍓戠", task_paths=task_paths)

    assert task_paths.root.joinpath("plan.md").exists()
    assert task_paths.root.joinpath("淇綏鍓戠.outline.md").exists()
    assert task_paths.root.joinpath("淇綏鍓戠.outline_vol1.md").exists()
    assert task_paths.documents_dir.joinpath("style_rules.md").exists()
    assert task_paths.documents_dir.joinpath("chapter_contracts.json").exists()


def test_extract_assets_then_build_plan_bundle_writes_full_stub_set(tmp_path: Path) -> None:
    book_title = "修罗剑神"
    task_paths = TaskPaths.from_root(tmp_path / "task")
    task_paths.ensure_dirs()

    extract_assets(book_title=book_title, task_paths=task_paths)
    build_plan_bundle(book_title=book_title, task_paths=task_paths)

    assert task_paths.documents_dir.joinpath(f"{book_title}.characters.md").read_text(encoding="utf-8") == "# 角色档案\n"
    assert task_paths.documents_dir.joinpath(f"{book_title}.world.md").read_text(encoding="utf-8") == "# 世界设定\n"
    assert task_paths.documents_dir.joinpath(f"{book_title}.foreshadowing.md").read_text(encoding="utf-8") == "# 伏笔注册表\n"
    assert task_paths.documents_dir.joinpath(f"{book_title}.threads.md").read_text(encoding="utf-8") == "# 线索追踪\n"
    assert task_paths.documents_dir.joinpath(f"{book_title}.chapter_summaries.md").read_text(encoding="utf-8") == "# 章节摘要\n"

    assert task_paths.root.joinpath("plan.md").read_text(encoding="utf-8") == f"# {book_title} plan\n"
    assert task_paths.root.joinpath(f"{book_title}.outline.md").read_text(encoding="utf-8") == f"# {book_title} outline\n"

    for volume in range(1, 6):
        assert task_paths.root.joinpath(f"{book_title}.outline_vol{volume}.md").read_text(encoding="utf-8") == f"# volume {volume}\n"

    assert task_paths.documents_dir.joinpath(STYLE_RULES_FILENAME).read_text(encoding="utf-8") == "# style rules\n"
    assert json.loads(task_paths.documents_dir.joinpath(CHAPTER_CONTRACTS_FILENAME).read_text(encoding="utf-8")) == {
        "chapters": [{"chapter": 1, "goal": "setup conflict"}]
    }
    assert json.loads(task_paths.documents_dir.joinpath(REVIEW_RUBRICS_FILENAME).read_text(encoding="utf-8")) == {
        "mechanical": {"word_count": [1800, 2400]}
    }
