import pytest
from pydantic import ValidationError

from fiction_codex.models.pipeline import (
    BatchStatus,
    ChapterRecord,
    ChapterStatus,
    PipelineStage,
    TaskConfig,
)
from fiction_codex.models.reviews import RegressionReport, ReviewIssue, ReviewReport, ReviewStatus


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


def test_task_config_defaults_include_kimi_ready_size_limits() -> None:
    config = TaskConfig(
        task_dir="out/demo",
        source_txt="source.txt",
        book_title="演示小说",
    )

    assert config.backend == "deterministic"
    assert config.llm_model is None
    assert config.llm_base_url is None
    assert config.llm_api_key_env is None
    assert config.llm_temperature is None
    assert config.max_completion_tokens is None
    assert config.llm_timeout_seconds == 60.0
    assert config.llm_max_retries == 2
    assert config.llm_thinking is None
    assert config.chapter_min_chars == 1100
    assert config.chapter_max_chars == 2500
    assert config.target_total_chars is None


def test_openai_compatible_requires_provider_fields() -> None:
    with pytest.raises(ValidationError):
        TaskConfig(
            task_dir="out/demo",
            source_txt="source.txt",
            book_title="演示小说",
            backend="openai-compatible",
            llm_model="provider-model",
        )


def test_kimi_accepts_thinking_and_generic_backend_rejects_it() -> None:
    kimi = TaskConfig(
        task_dir="out/demo",
        source_txt="source.txt",
        book_title="演示小说",
        backend="kimi",
        llm_thinking="disabled",
    )
    assert kimi.llm_thinking == "disabled"

    with pytest.raises(ValidationError):
        TaskConfig(
            task_dir="out/demo",
            source_txt="source.txt",
            book_title="演示小说",
            backend="openai-compatible",
            llm_base_url="https://api.example.com/v1",
            llm_api_key_env="PROVIDER_API_KEY",
            llm_model="provider-model",
            llm_thinking="disabled",
        )


def test_task_config_rejects_impossible_word_budget() -> None:
    with pytest.raises(ValidationError):
        TaskConfig(
            task_dir="out/demo",
            source_txt="source.txt",
            book_title="演示小说",
            chapter_target=60,
            target_min_chars=70_000,
            target_max_chars=150_000,
            chapter_min_chars=100,
            chapter_max_chars=1000,
        )


def test_task_config_rejects_invalid_batch_size() -> None:
    with pytest.raises(ValidationError):
        TaskConfig(
            task_dir="out/demo",
            source_txt="source.txt",
            book_title="演示小说",
            batch_size=0,
        )


def test_chapter_record_accepts_stage1_numeric_deps() -> None:
    record = ChapterRecord.model_validate(
        {
            "chapter_number": 2,
            "title": "",
            "status": "PLANNED",
            "deps": [1],
        }
    )

    assert record.chapter_number == 2
    assert record.status == ChapterStatus.PLANNED
    assert record.deps == [1]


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


def test_review_issue_json_dump_preserves_warn_status() -> None:
    issue = ReviewIssue(
        code="tone-drift",
        message="Voice shifted in the middle of the chapter",
        severity=ReviewStatus.WARN,
        chapter_number=2,
    )

    assert issue.model_dump(mode="json") == {
        "code": "tone-drift",
        "message": "Voice shifted in the middle of the chapter",
        "severity": "WARN",
        "chapter": None,
        "chapter_number": 2,
    }


def test_review_report_json_dump_preserves_pass_and_warn_statuses() -> None:
    report = ReviewReport(
        kind="style",
        batch_label="ch01-02",
        status=ReviewStatus.PASS,
        score=92,
        issues=[
            ReviewIssue(
                code="minor-rhythm",
                message="One transition is abrupt",
                severity=ReviewStatus.WARN,
                chapter_number=1,
            )
        ],
        summary="Ready for archive",
    )

    assert report.model_dump(mode="json") == {
        "kind": "style",
        "batch_label": "ch01-02",
        "status": "PASS",
        "score": 92,
        "issues": [
            {
                "code": "minor-rhythm",
                "message": "One transition is abrupt",
                "severity": "WARN",
                "chapter": None,
                "chapter_number": 1,
            }
        ],
        "summary": "Ready for archive",
    }


def test_regression_report_json_dump_preserves_fail_statuses() -> None:
    report = RegressionReport(
        batch_label="ch03-04",
        status=ReviewStatus.FAIL,
        passed_checks=["chapter-count"],
        failed_checks=[
            ReviewIssue(
                code="continuity-break",
                message="Dependency was contradicted",
                severity=ReviewStatus.FAIL,
                chapter_number=4,
            )
        ],
        summary="Requires rewrite",
    )

    assert report.model_dump(mode="json") == {
        "batch_label": "ch03-04",
        "status": "FAIL",
        "l1_passed": False,
        "l2_passed": False,
        "l3_passed": False,
        "passed_checks": ["chapter-count"],
        "failed_checks": [
            {
                "code": "continuity-break",
                "message": "Dependency was contradicted",
                "severity": "FAIL",
                "chapter": None,
                "chapter_number": 4,
            }
        ],
        "summary": "Requires rewrite",
    }
