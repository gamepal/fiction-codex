import json
from pathlib import Path

from fiction_codex.agents import AgentRequest, AgentResult
from fiction_codex.io.files import read_json
from fiction_codex.models.pipeline import BatchStatus, ChapterStatus, PipelineStage, TaskConfig
from fiction_codex.models.reviews import ReviewStatus
from fiction_codex.orchestrator import run_configured_pipeline, run_stage1, run_stage2_batch
from fiction_codex.paths import TaskPaths
from fiction_codex.workers.quality_gate import BANNED_PHRASES


class SequenceBackend:
    def __init__(self, texts: list[str]) -> None:
        self.texts = texts
        self.calls: list[AgentRequest] = []

    def complete(self, request: AgentRequest) -> AgentResult:
        self.calls.append(request)
        index = min(len(self.calls) - 1, len(self.texts) - 1)
        return AgentResult(text=self.texts[index])


def _source(path: Path) -> Path:
    source = path / "source.txt"
    source.write_text("第一章 起风了\n正文\n第二章 转折\n正文\n", encoding="utf-8")
    return source


def _config(tmp_path: Path, *, chapter_target: int = 5) -> TaskConfig:
    return TaskConfig(
        task_dir=str(tmp_path / "task"),
        source_txt=str(_source(tmp_path)),
        book_title="演示小说",
        chapter_target=chapter_target,
        target_min_chars=10,
        target_max_chars=10_000,
        batch_size=2,
        pilot_chapters=3,
        stage1_max_retries=1,
        stage2_max_rewrites=2,
    )


def test_run_configured_pipeline_executes_pilot_before_remaining_batches(
    tmp_path: Path,
) -> None:
    config = _config(tmp_path, chapter_target=5)
    backend = SequenceBackend(["干净正文" * 400] * 5)

    run_configured_pipeline(config=config, backend=backend)

    paths = TaskPaths.from_root(Path(config.task_dir))
    batch_state = read_json(paths.batch_state_path)
    assert batch_state["batches"][0]["chapters"] == [1, 2, 3]
    assert batch_state["batches"][0]["status"] == BatchStatus.ARCHIVED.value
    assert batch_state["batches"][1]["chapters"] == [4, 5]
    pipeline_state = read_json(paths.pipeline_state_path)
    assert pipeline_state["stage"] == PipelineStage.COMPLETED.value


def test_pipeline_writes_state_events_and_agent_call_logs(tmp_path: Path) -> None:
    config = _config(tmp_path, chapter_target=3)
    backend = SequenceBackend(["干净正文" * 400] * 3)

    run_configured_pipeline(config=config, backend=backend)

    paths = TaskPaths.from_root(Path(config.task_dir))
    assert paths.pipeline_state_path.exists()
    event_lines = (paths.logs_dir / "events.jsonl").read_text(encoding="utf-8").splitlines()
    agent_lines = (paths.logs_dir / "agent_calls.jsonl").read_text(encoding="utf-8").splitlines()
    assert any(json.loads(line)["event"] == "pilot_gate_passed" for line in event_lines)
    assert len(agent_lines) == 3
    assert json.loads(agent_lines[0])["agent_name"] == "writer"


def test_stage2_warn_route_revises_and_writes_revision_report(tmp_path: Path) -> None:
    config = _config(tmp_path, chapter_target=3)
    paths = TaskPaths.from_root(Path(config.task_dir))
    run_stage1(config=config, task_paths=paths)
    backend = SequenceBackend([f"正文含有{BANNED_PHRASES[0]}需要修订{'正文' * 600}\n"] * 3)

    result = run_stage2_batch(
        config=config,
        task_paths=paths,
        batch_id=1,
        chapter_numbers=[1, 2, 3],
        backend=backend,
    )

    assert result.quality.status == ReviewStatus.PASS
    assert result.revision_mode == "revise-batch"
    assert (paths.quality_dir / "revision_report_batch_001_attempt_001.json").exists()
    assert BANNED_PHRASES[0] not in paths.chapter_path(1).read_text(encoding="utf-8")
    state = read_json(paths.completed_chapters_path)
    assert state["chapters"][0]["status"] == ChapterStatus.ARCHIVED.value


def test_stage2_fail_route_rewrites_until_pass(tmp_path: Path) -> None:
    config = _config(tmp_path, chapter_target=3)
    paths = TaskPaths.from_root(Path(config.task_dir))
    run_stage1(config=config, task_paths=paths)
    backend = SequenceBackend(["hello world\n", "hello world\n", "干净正文" * 400])

    result = run_stage2_batch(
        config=config,
        task_paths=paths,
        batch_id=1,
        chapter_numbers=[1],
        backend=backend,
    )

    assert result.quality.status == ReviewStatus.PASS
    assert result.revision_mode == "rewrite-batch"
    assert result.rewrite_count == 2
    assert len(backend.calls) == 3
    assert "hello" not in paths.chapter_path(1).read_text(encoding="utf-8")


def test_pilot_failure_after_retries_continues_with_human_review(tmp_path: Path) -> None:
    config = _config(tmp_path, chapter_target=4)
    backend = SequenceBackend(["hello world\n"] * 10)

    run_configured_pipeline(config=config, backend=backend)

    paths = TaskPaths.from_root(Path(config.task_dir))
    state = read_json(paths.completed_chapters_path)
    pilot = [chapter for chapter in state["chapters"] if chapter["chapter_number"] <= 3]
    assert all(chapter["status"] == ChapterStatus.NEEDS_HUMAN_REVIEW.value for chapter in pilot)
    batch_state = read_json(paths.batch_state_path)
    assert batch_state["batches"][0]["status"] == BatchStatus.NEEDS_HUMAN_REVIEW.value
    assert paths.final_text_path.exists()
