from pathlib import Path

import pytest

from fiction_codex.agents import AgentRequest, AgentResult, DeterministicAgentBackend
from fiction_codex.io.files import read_json, write_json
from fiction_codex.models.pipeline import ChapterStatus, TaskConfig
from fiction_codex.models.reviews import ReviewStatus
from fiction_codex.orchestrator import run_pipeline, run_stage1, run_stage2_batch
from fiction_codex.paths import TaskPaths


class TextBackend:
    def __init__(self, text: str) -> None:
        self.text = text

    def complete(self, request: AgentRequest) -> AgentResult:
        return AgentResult(text=self.text)


def _stage1(tmp_path: Path) -> tuple[TaskConfig, TaskPaths]:
    source = tmp_path / "source.txt"
    source.write_text("第一章 起风了\n正文A", encoding="utf-8")
    paths = TaskPaths.from_root(tmp_path / "task")
    config = TaskConfig(task_dir=str(paths.root), source_txt=str(source), book_title="演示小说")
    run_stage1(config=config, task_paths=paths)
    return config, paths


def test_stage2_batch_archives_clean_batch(tmp_path: Path) -> None:
    config, paths = _stage1(tmp_path)

    run_stage2_batch(
        config=config,
        task_paths=paths,
        batch_id=1,
        chapter_numbers=[1, 2],
        backend=DeterministicAgentBackend(),
    )

    state = read_json(paths.completed_chapters_path)
    batch_state = read_json(paths.batch_state_path)
    assert state["chapters"][0]["status"] == ChapterStatus.ARCHIVED.value
    assert state["chapters"][1]["status"] == ChapterStatus.ARCHIVED.value
    assert batch_state["batches"][0]["status"] == "ARCHIVED"
    assert paths.handoff_path(1).exists()
    assert (paths.quality_dir / "quality_report_batch_001.json").exists()
    assert (paths.quality_dir / "regression_batch_001.json").exists()
    assert (paths.quality_dir / "satellite_review_batch_001.json").exists()


def test_stage2_batch_revises_warn_batch_before_archive(tmp_path: Path) -> None:
    config, paths = _stage1(tmp_path)

    run_stage2_batch(
        config=config,
        task_paths=paths,
        batch_id=1,
        chapter_numbers=[1, 2],
        backend=TextBackend(f"空气仿佛凝固。{'正文' * 600}\n"),
    )

    state = read_json(paths.completed_chapters_path)
    quality = read_json(paths.quality_dir / "quality_report_batch_001.json")
    batch_state = read_json(paths.batch_state_path)
    assert quality["status"] == ReviewStatus.PASS.value
    assert (paths.quality_dir / "revision_report_batch_001_attempt_001.json").exists()
    assert state["chapters"][0]["status"] == ChapterStatus.ARCHIVED.value
    assert state["chapters"][1]["status"] == ChapterStatus.ARCHIVED.value
    assert batch_state["batches"][0]["status"] == "ARCHIVED"


def test_stage2_batch_trims_overlong_warn_batch_before_archive(tmp_path: Path) -> None:
    config, paths = _stage1(tmp_path)

    run_stage2_batch(
        config=config,
        task_paths=paths,
        batch_id=1,
        chapter_numbers=[1],
        backend=TextBackend(f"{'正文' * 1300}\n"),
    )

    chapter_text = paths.chapter_path(1).read_text(encoding="utf-8")
    state = read_json(paths.completed_chapters_path)
    quality = read_json(paths.quality_dir / "quality_report_batch_001.json")
    batch_state = read_json(paths.batch_state_path)
    assert 1100 <= len(chapter_text.strip()) <= 2500
    assert quality["status"] == ReviewStatus.PASS.value
    assert state["chapters"][0]["status"] == ChapterStatus.ARCHIVED.value
    assert batch_state["batches"][0]["status"] == "ARCHIVED"


def test_stage2_batch_marks_fail_fallback_for_human_review(tmp_path: Path) -> None:
    config, paths = _stage1(tmp_path)

    run_stage2_batch(
        config=config,
        task_paths=paths,
        batch_id=1,
        chapter_numbers=[1, 2],
        backend=TextBackend("hello world\n"),
    )

    state = read_json(paths.completed_chapters_path)
    quality = read_json(paths.quality_dir / "quality_report_batch_001.json")
    batch_state = read_json(paths.batch_state_path)
    assert quality["status"] == ReviewStatus.FAIL.value
    assert state["chapters"][0]["status"] == ChapterStatus.NEEDS_HUMAN_REVIEW.value
    assert state["chapters"][1]["status"] == ChapterStatus.NEEDS_HUMAN_REVIEW.value
    assert batch_state["batches"][0]["status"] == "NEEDS_HUMAN_REVIEW"


def test_stage2_batch_blocks_batch_on_regression_failure(tmp_path: Path) -> None:
    config, paths = _stage1(tmp_path)
    completed = read_json(paths.completed_chapters_path)
    completed["chapters"][1]["deps"] = [3]
    write_json(paths.completed_chapters_path, completed)

    with pytest.raises(RuntimeError, match="Regression failed for batch 001"):
        run_stage2_batch(
            config=config,
            task_paths=paths,
            batch_id=1,
            chapter_numbers=[2],
            backend=DeterministicAgentBackend(),
        )

    state = read_json(paths.completed_chapters_path)
    batch_state = read_json(paths.batch_state_path)
    assert batch_state["batches"][0]["status"] == "BLOCKED"
    assert state["chapters"][1]["status"] != ChapterStatus.ARCHIVED.value


def test_run_pipeline_processes_default_thirty_batches(tmp_path: Path) -> None:
    source = tmp_path / "source.txt"
    source.write_text("第一章 起风了\n正文A", encoding="utf-8")
    task_root = tmp_path / "task"

    run_pipeline(task_root=task_root, source_txt=source, book_title="演示小说")

    paths = TaskPaths.from_root(task_root)
    batch_state = read_json(paths.batch_state_path)
    rhythm_log = read_json(paths.rhythm_log_path)
    assert all(paths.chapter_path(chapter_number).exists() for chapter_number in range(1, 61))
    assert paths.handoff_path(30).exists()
    assert not paths.handoff_path(31).exists()
    assert len(rhythm_log["chapters"]) == 60
    assert len(batch_state["batches"]) == 30
