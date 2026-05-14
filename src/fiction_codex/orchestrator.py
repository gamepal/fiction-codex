from pathlib import Path

from fiction_codex.agents import AgentBackend, DeterministicAgentBackend
from fiction_codex.io.files import read_json, write_json
from fiction_codex.models.pipeline import BatchStatus, TaskConfig
from fiction_codex.models.reviews import ReviewStatus
from fiction_codex.paths import TaskPaths
from fiction_codex.workers.assembly import assemble_final_text
from fiction_codex.workers.handoff import write_handoff
from fiction_codex.workers.ingestor import ingest_txt
from fiction_codex.workers.quality_gate import run_quality_gate
from fiction_codex.workers.regression import run_regression
from fiction_codex.workers.reviser import choose_revision_mode
from fiction_codex.workers.satellite import update_satellites
from fiction_codex.workers.stage1_assets import build_stage1_assets
from fiction_codex.workers.writer import write_batch


def run_stage1(config: TaskConfig, task_paths: TaskPaths) -> None:
    task_paths.ensure_dirs()
    write_json(task_paths.config_path, config.model_dump(mode="json"))
    ingest_txt(source_txt=Path(config.source_txt), task_paths=task_paths)
    build_stage1_assets(config=config, task_paths=task_paths)


def _set_batch_state(
    task_paths: TaskPaths,
    batch_id: int,
    chapter_numbers: list[int],
    status: str,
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

    write_json(task_paths.batch_state_path, state)


def run_stage2_batch(
    config: TaskConfig,
    task_paths: TaskPaths,
    batch_id: int,
    chapter_numbers: list[int],
    backend: AgentBackend,
) -> None:
    _set_batch_state(
        task_paths=task_paths,
        batch_id=batch_id,
        chapter_numbers=chapter_numbers,
        status=BatchStatus.RUNNING.value,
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
    )
    revision_mode = choose_revision_mode(quality)
    needs_human_review = False
    if revision_mode == "rewrite-batch" and config.stage2_max_rewrites == 0:
        needs_human_review = True
    elif quality.status == ReviewStatus.FAIL:
        needs_human_review = True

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
        raise RuntimeError(f"Regression failed for batch {batch_id:03d}")

    update_satellites(
        task_paths=task_paths,
        batch_id=batch_id,
        chapter_numbers=chapter_numbers,
        needs_human_review=needs_human_review,
    )
    _set_batch_state(
        task_paths=task_paths,
        batch_id=batch_id,
        chapter_numbers=chapter_numbers,
        status=(
            BatchStatus.NEEDS_HUMAN_REVIEW.value
            if needs_human_review
            else BatchStatus.ARCHIVED.value
        ),
    )
    write_handoff(task_paths=task_paths, batch_id=batch_id, chapter_numbers=chapter_numbers)


def run_pipeline(task_root: Path, source_txt: Path, book_title: str) -> None:
    config = TaskConfig(
        task_dir=str(task_root),
        source_txt=str(source_txt),
        book_title=book_title,
    )
    task_paths = TaskPaths.from_root(task_root)
    backend = DeterministicAgentBackend()

    run_stage1(config=config, task_paths=task_paths)
    batch_id = 1
    for start in range(1, config.chapter_target + 1, config.batch_size):
        end = min(start + config.batch_size - 1, config.chapter_target)
        run_stage2_batch(
            config=config,
            task_paths=task_paths,
            batch_id=batch_id,
            chapter_numbers=list(range(start, end + 1)),
            backend=backend,
        )
        batch_id += 1
    assemble_final_text(config=config, task_paths=task_paths)
