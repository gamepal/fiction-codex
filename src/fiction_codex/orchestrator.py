from dataclasses import dataclass
from pathlib import Path

from fiction_codex.agents import AgentBackend
from fiction_codex.backends import create_agent_backend
from fiction_codex.io.files import read_json, write_json
from fiction_codex.models.pipeline import BatchStatus, PipelineStage, TaskConfig
from fiction_codex.models.reviews import RegressionReport, ReviewReport, ReviewStatus
from fiction_codex.paths import TaskPaths
from fiction_codex.workers.assembly import assemble_final_text
from fiction_codex.workers.audit import append_event, write_pipeline_state
from fiction_codex.workers.handoff import write_handoff
from fiction_codex.workers.ingestor import ingest_txt
from fiction_codex.workers.quality_gate import run_quality_gate
from fiction_codex.workers.regression import run_regression
from fiction_codex.workers.reviser import choose_revision_mode, revise_batch, write_rewrite_report
from fiction_codex.workers.satellite import update_satellites
from fiction_codex.workers.stage1_assets import build_stage1_assets
from fiction_codex.workers.word_budget import rebalance_remaining_targets
from fiction_codex.workers.writer import refresh_actual_chars, write_batch


@dataclass(frozen=True)
class BatchRunResult:
    batch_id: int
    chapter_numbers: list[int]
    quality: ReviewReport
    regression: RegressionReport
    revision_mode: str
    rewrite_count: int
    needs_human_review: bool


def run_stage1(config: TaskConfig, task_paths: TaskPaths) -> None:
    task_paths.ensure_dirs()
    write_pipeline_state(
        task_paths,
        stage=PipelineStage.STAGE_1,
        status=BatchStatus.RUNNING,
        message="Stage 1 started.",
    )
    append_event(
        task_paths,
        event="stage1_started",
        stage=PipelineStage.STAGE_1,
        status=BatchStatus.RUNNING,
    )
    write_json(task_paths.config_path, config.model_dump(mode="json"))
    ingest_txt(source_txt=Path(config.source_txt), task_paths=task_paths)
    build_stage1_assets(config=config, task_paths=task_paths)
    write_pipeline_state(
        task_paths,
        stage=PipelineStage.STAGE_1,
        status=ReviewStatus.PASS,
        message="Stage 1 assets generated.",
    )
    append_event(
        task_paths,
        event="stage1_completed",
        stage=PipelineStage.STAGE_1,
        status=ReviewStatus.PASS,
    )


def _set_batch_state(
    task_paths: TaskPaths,
    batch_id: int,
    chapter_numbers: list[int],
    status: str,
    *,
    attempts: int | None = None,
    rewrite_count: int | None = None,
    quality_status: str | None = None,
    revision_mode: str | None = None,
) -> None:
    if task_paths.batch_state_path.exists():
        state = read_json(task_paths.batch_state_path)
    else:
        state = {"batches": []}

    batches = state.setdefault("batches", [])
    record = next(
        (batch for batch in batches if batch.get("batch_id") == batch_id),
        None,
    )
    if record is None:
        record = {
            "batch_id": batch_id,
            "chapters": list(chapter_numbers),
            "status": status,
            "attempts": 0,
            "rewrite_count": 0,
        }
        batches.append(record)
    else:
        record.update(
            {
                "chapters": list(chapter_numbers),
                "status": status,
            }
        )
        record.setdefault("attempts", 0)
        record.setdefault("rewrite_count", 0)

    if attempts is not None:
        record["attempts"] = attempts
    if rewrite_count is not None:
        record["rewrite_count"] = rewrite_count
    if quality_status is not None:
        record["quality_status"] = quality_status
    if revision_mode is not None:
        record["revision_mode"] = revision_mode

    write_json(task_paths.batch_state_path, state)


def run_stage2_batch(
    config: TaskConfig,
    task_paths: TaskPaths,
    batch_id: int,
    chapter_numbers: list[int],
    backend: AgentBackend,
) -> BatchRunResult:
    write_pipeline_state(
        task_paths,
        stage=PipelineStage.STAGE_2,
        status=BatchStatus.RUNNING,
        current_batch=batch_id,
        message=f"Batch {batch_id:03d} started.",
    )
    append_event(
        task_paths,
        event="batch_started",
        stage=PipelineStage.STAGE_2,
        status=BatchStatus.RUNNING,
        metadata={"batch_id": batch_id, "chapters": chapter_numbers},
    )
    _set_batch_state(
        task_paths=task_paths,
        batch_id=batch_id,
        chapter_numbers=chapter_numbers,
        status=BatchStatus.RUNNING.value,
        attempts=1,
    )
    write_batch(
        config=config,
        task_paths=task_paths,
        chapter_numbers=chapter_numbers,
        backend=backend,
    )
    quality = run_quality_gate(
        task_paths=task_paths,
        batch_id=batch_id,
        chapter_numbers=chapter_numbers,
        chapter_min_chars=config.chapter_min_chars,
        chapter_max_chars=config.chapter_max_chars,
    )
    revision_mode = choose_revision_mode(quality)
    rewrite_count = 0

    if quality.status == ReviewStatus.WARN:
        _set_batch_state(
            task_paths=task_paths,
            batch_id=batch_id,
            chapter_numbers=chapter_numbers,
            status=BatchStatus.WARN_REVISION.value,
            quality_status=quality.status.value,
            revision_mode=revision_mode,
        )
        append_event(
            task_paths,
            event="batch_warn_revision",
            stage=PipelineStage.STAGE_2,
            status=BatchStatus.WARN_REVISION,
            metadata={"batch_id": batch_id, "issues": len(quality.issues)},
        )
        revise_batch(
            task_paths=task_paths,
            batch_id=batch_id,
            chapter_numbers=chapter_numbers,
            attempt=1,
            source_report=quality,
        )
        refresh_actual_chars(task_paths=task_paths, chapter_numbers=chapter_numbers)
        quality = run_quality_gate(
            task_paths=task_paths,
            batch_id=batch_id,
            chapter_numbers=chapter_numbers,
            chapter_min_chars=config.chapter_min_chars,
            chapter_max_chars=config.chapter_max_chars,
        )
        if quality.status == ReviewStatus.FAIL:
            revision_mode = "rewrite-batch"

    if quality.status == ReviewStatus.FAIL:
        revision_mode = "rewrite-batch"
        _set_batch_state(
            task_paths=task_paths,
            batch_id=batch_id,
            chapter_numbers=chapter_numbers,
            status=BatchStatus.FAIL_REWRITE.value,
            quality_status=quality.status.value,
            revision_mode=revision_mode,
        )
        while quality.status == ReviewStatus.FAIL and rewrite_count < config.stage2_max_rewrites:
            rewrite_count += 1
            append_event(
                task_paths,
                event="batch_rewrite_attempt",
                stage=PipelineStage.STAGE_2,
                status=BatchStatus.FAIL_REWRITE,
                metadata={"batch_id": batch_id, "attempt": rewrite_count},
            )
            write_batch(
                config=config,
                task_paths=task_paths,
                chapter_numbers=chapter_numbers,
                backend=backend,
            )
            write_rewrite_report(
                task_paths=task_paths,
                batch_id=batch_id,
                attempt=rewrite_count,
                source_report=quality,
            )
            quality = run_quality_gate(
                task_paths=task_paths,
                batch_id=batch_id,
                chapter_numbers=chapter_numbers,
                chapter_min_chars=config.chapter_min_chars,
                chapter_max_chars=config.chapter_max_chars,
            )
            _set_batch_state(
                task_paths=task_paths,
                batch_id=batch_id,
                chapter_numbers=chapter_numbers,
                status=BatchStatus.FAIL_REWRITE.value,
                attempts=rewrite_count + 1,
                rewrite_count=rewrite_count,
                quality_status=quality.status.value,
                revision_mode=revision_mode,
            )

    if quality.status == ReviewStatus.WARN and revision_mode == "rewrite-batch":
        revise_batch(
            task_paths=task_paths,
            batch_id=batch_id,
            chapter_numbers=chapter_numbers,
            attempt=rewrite_count + 1,
            source_report=quality,
        )
        refresh_actual_chars(task_paths=task_paths, chapter_numbers=chapter_numbers)
        quality = run_quality_gate(
            task_paths=task_paths,
            batch_id=batch_id,
            chapter_numbers=chapter_numbers,
            chapter_min_chars=config.chapter_min_chars,
            chapter_max_chars=config.chapter_max_chars,
        )

    needs_human_review = quality.status != ReviewStatus.PASS

    _set_batch_state(
        task_paths=task_paths,
        batch_id=batch_id,
        chapter_numbers=chapter_numbers,
        status=BatchStatus.REGRESSION_TESTING.value,
        attempts=rewrite_count + 1,
        rewrite_count=rewrite_count,
        quality_status=quality.status.value,
        revision_mode=revision_mode,
    )
    regression = run_regression(
        task_paths=task_paths,
        batch_id=batch_id,
        chapter_numbers=chapter_numbers,
    )
    if regression.status == ReviewStatus.FAIL:
        _set_batch_state(
            task_paths=task_paths,
            batch_id=batch_id,
            chapter_numbers=chapter_numbers,
            status=BatchStatus.BLOCKED.value,
        )
        write_pipeline_state(
            task_paths,
            stage=PipelineStage.STAGE_2,
            status=BatchStatus.BLOCKED,
            current_batch=batch_id,
            message=f"Regression failed for batch {batch_id:03d}.",
        )
        append_event(
            task_paths,
            event="batch_regression_failed",
            stage=PipelineStage.STAGE_2,
            status=BatchStatus.BLOCKED,
            metadata={"batch_id": batch_id},
        )
        raise RuntimeError(f"Regression failed for batch {batch_id:03d}")

    update_satellites(
        task_paths=task_paths,
        batch_id=batch_id,
        chapter_numbers=chapter_numbers,
        needs_human_review=needs_human_review,
    )
    budget_result = rebalance_remaining_targets(config=config, task_paths=task_paths)
    if not budget_result.possible:
        needs_human_review = True
        append_event(
            task_paths,
            event="word-budget-impossible",
            stage=PipelineStage.STAGE_2,
            status=BatchStatus.NEEDS_HUMAN_REVIEW,
            message=budget_result.reason,
            metadata={"batch_id": batch_id},
        )
    final_status = (
        BatchStatus.NEEDS_HUMAN_REVIEW.value
        if needs_human_review
        else BatchStatus.ARCHIVED.value
    )
    _set_batch_state(
        task_paths=task_paths,
        batch_id=batch_id,
        chapter_numbers=chapter_numbers,
        status=final_status,
        attempts=rewrite_count + 1,
        rewrite_count=rewrite_count,
        quality_status=quality.status.value,
        revision_mode=revision_mode,
    )
    write_handoff(task_paths=task_paths, batch_id=batch_id, chapter_numbers=chapter_numbers)
    append_event(
        task_paths,
        event="batch_completed",
        stage=PipelineStage.STAGE_2,
        status=final_status,
        metadata={
            "batch_id": batch_id,
            "quality_status": quality.status.value,
            "rewrite_count": rewrite_count,
            "needs_human_review": needs_human_review,
        },
    )
    return BatchRunResult(
        batch_id=batch_id,
        chapter_numbers=chapter_numbers,
        quality=quality,
        regression=regression,
        revision_mode=revision_mode,
        rewrite_count=rewrite_count,
        needs_human_review=needs_human_review,
    )


def run_pilot_gate(
    *,
    config: TaskConfig,
    task_paths: TaskPaths,
    backend: AgentBackend,
) -> BatchRunResult:
    pilot_count = min(config.pilot_chapters, config.chapter_target)
    chapter_numbers = list(range(1, pilot_count + 1))
    max_attempts = config.stage1_max_retries + 1
    write_pipeline_state(
        task_paths,
        stage=PipelineStage.PILOT_GATE,
        status=BatchStatus.RUNNING,
        current_batch=1,
        message="Pilot gate started.",
    )

    last_result: BatchRunResult | None = None
    for attempt in range(1, max_attempts + 1):
        append_event(
            task_paths,
            event="pilot_gate_attempt",
            stage=PipelineStage.PILOT_GATE,
            status=BatchStatus.RUNNING,
            metadata={"attempt": attempt, "chapters": chapter_numbers},
        )
        last_result = run_stage2_batch(
            config=config,
            task_paths=task_paths,
            batch_id=1,
            chapter_numbers=chapter_numbers,
            backend=backend,
        )
        if last_result.quality.status == ReviewStatus.PASS and not last_result.needs_human_review:
            write_pipeline_state(
                task_paths,
                stage=PipelineStage.PILOT_GATE,
                status=ReviewStatus.PASS,
                current_batch=1,
                message="Pilot gate passed.",
            )
            append_event(
                task_paths,
                event="pilot_gate_passed",
                stage=PipelineStage.PILOT_GATE,
                status=ReviewStatus.PASS,
                metadata={"attempt": attempt},
            )
            return last_result

        if attempt < max_attempts:
            append_event(
                task_paths,
                event="pilot_gate_stage1_retry",
                stage=PipelineStage.PILOT_GATE,
                status=BatchStatus.WARN_REVISION,
                metadata={"attempt": attempt},
            )
            build_stage1_assets(config=config, task_paths=task_paths)

    if last_result is None:
        raise RuntimeError("Pilot gate did not run")

    write_pipeline_state(
        task_paths,
        stage=PipelineStage.PILOT_GATE,
        status=BatchStatus.NEEDS_HUMAN_REVIEW,
        current_batch=1,
        message="Pilot gate exhausted retries; continuing with human review marker.",
    )
    append_event(
        task_paths,
        event="pilot_gate_needs_human_review",
        stage=PipelineStage.PILOT_GATE,
        status=BatchStatus.NEEDS_HUMAN_REVIEW,
        metadata={"attempts": max_attempts},
    )
    return last_result


def run_configured_pipeline(
    *,
    config: TaskConfig,
    backend: AgentBackend | None = None,
) -> None:
    task_paths = TaskPaths.from_root(Path(config.task_dir))
    active_backend = backend or create_agent_backend(config)

    try:
        run_stage1(config=config, task_paths=task_paths)
        pilot_count = min(config.pilot_chapters, config.chapter_target)
        run_pilot_gate(config=config, task_paths=task_paths, backend=active_backend)

        batch_id = 2
        write_pipeline_state(
            task_paths,
            stage=PipelineStage.STAGE_2,
            status=BatchStatus.RUNNING,
            message="Stage 2 full production started.",
        )
        for start in range(pilot_count + 1, config.chapter_target + 1, config.batch_size):
            end = min(start + config.batch_size - 1, config.chapter_target)
            run_stage2_batch(
                config=config,
                task_paths=task_paths,
                batch_id=batch_id,
                chapter_numbers=list(range(start, end + 1)),
                backend=active_backend,
            )
            batch_id += 1

        write_pipeline_state(
            task_paths,
            stage=PipelineStage.STAGE_3,
            status=BatchStatus.RUNNING,
            message="Stage 3 assembly started.",
        )
        append_event(
            task_paths,
            event="stage3_started",
            stage=PipelineStage.STAGE_3,
            status=BatchStatus.RUNNING,
        )
        assemble_final_text(config=config, task_paths=task_paths)
        write_pipeline_state(
            task_paths,
            stage=PipelineStage.COMPLETED,
            status=ReviewStatus.PASS,
            message="Pipeline completed.",
        )
        append_event(
            task_paths,
            event="pipeline_completed",
            stage=PipelineStage.COMPLETED,
            status=ReviewStatus.PASS,
        )
    except Exception as exc:
        write_pipeline_state(
            task_paths,
            stage=PipelineStage.FAILED,
            status=ReviewStatus.FAIL,
            message=str(exc),
        )
        append_event(
            task_paths,
            event="pipeline_failed",
            stage=PipelineStage.FAILED,
            status=ReviewStatus.FAIL,
            message=str(exc),
        )
        raise


def run_pipeline(task_root: Path, source_txt: Path, book_title: str) -> None:
    config = TaskConfig(
        task_dir=str(task_root),
        source_txt=str(source_txt),
        book_title=book_title,
    )
    run_configured_pipeline(config=config)
