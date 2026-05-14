import pytest
from pydantic import ValidationError

from fiction_codex.models.pipeline import (
    BatchStatus,
    ChapterStatus,
    PipelineStage,
    TaskConfig,
)
from fiction_codex.models.reviews import ReviewStatus


def test_task_config_defaults_match_prd() -> None:
    config = TaskConfig(
        task_dir="out/demo",
        source_txt="source.txt",
        book_title="演示小说",
    )

    assert config.chapter_target == 60
    assert config.target_min_chars == 70_000
    assert config.target_max_chars == 150_000
    assert config.batch_size == 2
    assert config.climax_batch_size == 1
    assert config.pilot_chapters == 3
    assert config.stage1_max_retries == 3
    assert config.stage2_max_rewrites == 3
    assert config.quality_target == 90
    assert config.manual_review_frequency == 10


def test_task_config_rejects_invalid_batch_size() -> None:
    with pytest.raises(ValidationError):
        TaskConfig(
            task_dir="out/demo",
            source_txt="source.txt",
            book_title="演示小说",
            batch_size=0,
        )


def test_pipeline_statuses_use_prd_values() -> None:
    assert ChapterStatus.PLANNED.value == "PLANNED"
    assert ChapterStatus.DRAFTING.value == "DRAFTING"
    assert ChapterStatus.REVIEWING.value == "REVIEWING"
    assert ChapterStatus.REVISING.value == "REVISING"
    assert ChapterStatus.PASSED.value == "PASSED"
    assert ChapterStatus.ARCHIVED.value == "ARCHIVED"
    assert ChapterStatus.NEEDS_HUMAN_REVIEW.value == "NEEDS_HUMAN_REVIEW"
    assert ChapterStatus.BLOCKED.value == "BLOCKED"

    assert BatchStatus.READY.value == "READY"
    assert BatchStatus.RUNNING.value == "RUNNING"
    assert BatchStatus.WARN_REVISION.value == "WARN_REVISION"
    assert BatchStatus.FAIL_REWRITE.value == "FAIL_REWRITE"
    assert BatchStatus.REGRESSION_TESTING.value == "REGRESSION_TESTING"
    assert BatchStatus.ARCHIVED.value == "ARCHIVED"
    assert BatchStatus.NEEDS_HUMAN_REVIEW.value == "NEEDS_HUMAN_REVIEW"
    assert BatchStatus.BLOCKED.value == "BLOCKED"

    assert PipelineStage.STAGE_1.value == "STAGE_1"
    assert PipelineStage.PILOT_GATE.value == "PILOT_GATE"
    assert PipelineStage.STAGE_2.value == "STAGE_2"
    assert PipelineStage.STAGE_3.value == "STAGE_3"
    assert PipelineStage.COMPLETED.value == "COMPLETED"
    assert PipelineStage.FAILED.value == "FAILED"

    assert ReviewStatus.PASS.value == "PASS"
    assert ReviewStatus.WARN.value == "WARN"
    assert ReviewStatus.FAIL.value == "FAIL"
