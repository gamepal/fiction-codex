from fiction_codex.models.reviews import ReviewReport


def choose_revision_mode(report: ReviewReport) -> str:
    if report.kind == "mechanical":
        return "patch-lines"
    if report.kind == "style":
        return "rewrite-chapters"
    if report.kind == "continuity":
        return "rewrite-batch"
    return "rewrite-batch"
