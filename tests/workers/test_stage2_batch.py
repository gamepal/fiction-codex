from pathlib import Path

from fiction_codex.agents import DeterministicAgentBackend
from fiction_codex.io.files import read_json
from fiction_codex.models.pipeline import ChapterStatus, TaskConfig
from fiction_codex.orchestrator import run_stage1, run_stage2_batch
from fiction_codex.paths import TaskPaths


def test_stage2_batch_archives_clean_batch(tmp_path: Path) -> None:
    source = tmp_path / "source.txt"
    source.write_text("第一章 起风了\n正文A", encoding="utf-8")
    paths = TaskPaths.from_root(tmp_path / "task")
    config = TaskConfig(task_dir=str(paths.root), source_txt=str(source), book_title="演示小说")
    run_stage1(config=config, task_paths=paths)

    run_stage2_batch(
        config=config,
        task_paths=paths,
        batch_id=1,
        chapter_numbers=[1, 2],
        backend=DeterministicAgentBackend(),
    )

    state = read_json(paths.completed_chapters_path)
    assert state["chapters"][0]["status"] == ChapterStatus.ARCHIVED.value
    assert state["chapters"][1]["status"] == ChapterStatus.ARCHIVED.value
    assert paths.handoff_path(1).exists()
    assert (paths.quality_dir / "quality_report_batch_001.json").exists()
    assert (paths.quality_dir / "regression_batch_001.json").exists()
    assert (paths.quality_dir / "satellite_review_batch_001.json").exists()
