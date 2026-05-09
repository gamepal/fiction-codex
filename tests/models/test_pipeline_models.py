import pytest
from pydantic import ValidationError

from fiction_codex.models.pipeline import ChapterState, PipelineStage
from fiction_codex.models.pipeline import TaskConfig
from fiction_codex.models.reviews import ReviewReport, ReviewStatus


def test_review_report_defaults() -> None:
    report = ReviewReport(kind="mechanical", batch_label="ch01-03")
    assert report.status is ReviewStatus.FAIL
    assert report.issues == []
    assert PipelineStage.WRITING.value == "writing"
    assert ChapterState.PASSED.value == "passed"


def test_models_reject_extra_fields() -> None:
    with pytest.raises(ValidationError):
        ReviewReport(kind="mechanical", batch_label="ch01-03", unexpected=True)

    with pytest.raises(ValidationError):
        TaskConfig(task_dir="task", source_txt="source.txt", extra_field="value")


def test_models_reject_invalid_numeric_values() -> None:
    with pytest.raises(ValidationError):
        TaskConfig(task_dir="task", source_txt="source.txt", chapter_target=0)

    with pytest.raises(ValidationError):
        TaskConfig(task_dir="task", source_txt="source.txt", batch_size=0)

    with pytest.raises(ValidationError):
        ReviewReport(kind="mechanical", batch_label="ch01-03", score=-1)

    with pytest.raises(ValidationError):
        ReviewReport(kind="mechanical", batch_label="ch01-03", score=101)
