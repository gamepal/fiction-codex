from pathlib import Path

from fiction_codex.io.files import read_json
from fiction_codex.models.pipeline import ChapterStatus, TaskConfig
from fiction_codex.paths import TaskPaths
from fiction_codex.workers.ingestor import ingest_txt
from fiction_codex.workers.stage1_assets import build_stage1_assets


def test_stage1_creates_canonical_documents_and_60_planned_chapters(tmp_path: Path) -> None:
    source = tmp_path / "source.txt"
    source.write_text("第一章 起风了\n正文A", encoding="utf-8")
    paths = TaskPaths.from_root(tmp_path / "task")
    paths.ensure_dirs()
    config = TaskConfig(task_dir=str(paths.root), source_txt=str(source), book_title="演示小说")
    ingest_txt(source_txt=source, task_paths=paths)

    build_stage1_assets(config=config, task_paths=paths)

    required_docs = [
        "requirement_analysis.md",
        "structure_design.md",
        "world_bible.md",
        "char_profiles.md",
        "foreshadowing_registry.json",
        "plot_threads.md",
        "chapter_summaries.md",
        "outline_vol_1.md",
        "outline_vol_2.md",
        "outline_vol_3.md",
        "outline_vol_4.md",
    ]
    for name in required_docs:
        assert (paths.documents_dir / name).exists()

    outline_vol_1 = (paths.documents_dir / "outline_vol_1.md").read_text(encoding="utf-8")
    outline_vol_4 = (paths.documents_dir / "outline_vol_4.md").read_text(encoding="utf-8")
    assert outline_vol_1.count("## Ch ") == 15
    assert "- Deps: none" in outline_vol_1
    assert "- Deps: Ch 001" in outline_vol_1
    assert "## Ch 060" in outline_vol_4

    completed = read_json(paths.completed_chapters_path)
    assert len(completed["chapters"]) == 60
    assert completed["chapters"][0]["status"] == ChapterStatus.PLANNED.value
    assert completed["chapters"][0]["deps"] == []
    assert completed["chapters"][1]["deps"] == [1]

    assert read_json(paths.batch_state_path) == {"batches": []}
    assert read_json(paths.foreshadowing_deps_path)["foreshadowing"] == []
    assert read_json(paths.rhythm_log_path)["chapters"] == []


def test_stage1_writes_target_chars_for_every_chapter(tmp_path: Path) -> None:
    source = tmp_path / "source.txt"
    source.write_text("第一章 起风了\n正文", encoding="utf-8")
    paths = TaskPaths.from_root(tmp_path / "task")
    config = TaskConfig(task_dir=str(paths.root), source_txt=str(source), book_title="演示小说")

    build_stage1_assets(config=config, task_paths=paths)

    state = read_json(paths.completed_chapters_path)
    targets = [chapter["target_chars"] for chapter in state["chapters"]]
    assert len(targets) == 60
    assert min(targets) >= 1100
    assert max(targets) <= 2500
    assert 70_000 <= sum(targets) <= 150_000
