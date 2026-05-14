from fiction_codex.models.reviews import ReviewReport


def choose_revision_mode(report: ReviewReport) -> str:
    if report.status == "PASS":
        return "none"
    if report.status == "WARN":
        return "revise-batch"
    if report.status == "FAIL":
        return "rewrite-batch"
    if report.kind == "mechanical":
        return "patch-lines"
    if report.kind == "style":
        return "rewrite-chapters"
    if report.kind == "continuity":
        return "rewrite-batch"
    return "rewrite-batch"
