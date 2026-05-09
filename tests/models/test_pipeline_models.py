from fiction_codex.models.pipeline import ChapterState, PipelineStage
from fiction_codex.models.reviews import ReviewReport, ReviewStatus


def test_review_report_defaults() -> None:
    report = ReviewReport(kind="mechanical", batch_label="ch01-03")
    assert report.status is ReviewStatus.FAIL
    assert report.issues == []
    assert PipelineStage.WRITING.value == "writing"
    assert ChapterState.PASSED.value == "passed"
