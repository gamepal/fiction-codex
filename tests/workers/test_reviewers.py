from fiction_codex.models.reviews import ReviewIssue, ReviewReport, ReviewStatus
from fiction_codex.workers.reviser import choose_revision_mode


def test_choose_revision_mode_returns_noop_for_pass() -> None:
    report = ReviewReport(kind="quality", batch_label="batch_001", status=ReviewStatus.PASS)
    assert choose_revision_mode(report) == "none"


def test_choose_revision_mode_returns_revision_for_warn() -> None:
    report = ReviewReport(
        kind="quality",
        batch_label="batch_001",
        status=ReviewStatus.WARN,
        issues=[ReviewIssue(code="banned-phrase", message="Found banned phrase")],
    )
    assert choose_revision_mode(report) == "revise-batch"


def test_choose_revision_mode_returns_rewrite_for_fail() -> None:
    report = ReviewReport(
        kind="quality",
        batch_label="batch_001",
        status=ReviewStatus.FAIL,
        issues=[ReviewIssue(code="english-leak", message="Found English leak")],
    )
    assert choose_revision_mode(report) == "rewrite-batch"
