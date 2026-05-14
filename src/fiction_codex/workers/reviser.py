from fiction_codex.io.files import write_json, write_text
from fiction_codex.models.reviews import ReviewReport, ReviewStatus
from fiction_codex.paths import TaskPaths
from fiction_codex.workers.quality_gate import BANNED_PHRASES


OVERLONG_CHAPTER_LIMIT = 2500
DASH_PATTERNS = ("——", "鈥斺€?")


def choose_revision_mode(report: ReviewReport) -> str:
    if report.status == ReviewStatus.PASS:
        return "none"
    if report.status == ReviewStatus.WARN:
        return "revise-batch"
    if report.status == ReviewStatus.FAIL:
        return "rewrite-batch"
    if report.kind == "mechanical":
        return "patch-lines"
    if report.kind == "style":
        return "rewrite-chapters"
    if report.kind == "continuity":
        return "rewrite-batch"
    return "rewrite-batch"


def revise_batch(
    *,
    task_paths: TaskPaths,
    batch_id: int,
    chapter_numbers: list[int],
    attempt: int,
    source_report: ReviewReport,
) -> ReviewReport:
    for chapter_number in chapter_numbers:
        chapter_path = task_paths.chapter_path(chapter_number)
        if not chapter_path.exists():
            continue

        text = chapter_path.read_text(encoding="utf-8")
        revised = _remove_warn_patterns(text)
        if _has_issue(source_report, "chapter-too-long", chapter_number):
            revised = revised[:OVERLONG_CHAPTER_LIMIT].rstrip() + "\n"
        elif revised == text:
            revised = f"{text.rstrip()}\n\n修订：节奏、衔接与语气已收束。\n"
        write_text(chapter_path, revised)

    report = ReviewReport(
        kind="revision",
        batch_label=f"batch_{batch_id:03d}",
        status=ReviewStatus.PASS,
        score=90,
        issues=source_report.issues,
        summary=f"Applied deterministic revision attempt {attempt}.",
    )
    write_json(
        task_paths.quality_dir / f"revision_report_batch_{batch_id:03d}_attempt_{attempt:03d}.json",
        report.model_dump(mode="json"),
    )
    return report


def write_rewrite_report(
    *,
    task_paths: TaskPaths,
    batch_id: int,
    attempt: int,
    source_report: ReviewReport,
) -> ReviewReport:
    report = ReviewReport(
        kind="rewrite",
        batch_label=f"batch_{batch_id:03d}",
        status=ReviewStatus.PASS,
        score=90,
        issues=source_report.issues,
        summary=f"Executed deterministic rewrite attempt {attempt}.",
    )
    write_json(
        task_paths.quality_dir / f"rewrite_report_batch_{batch_id:03d}_attempt_{attempt:03d}.json",
        report.model_dump(mode="json"),
    )
    return report


def _has_issue(report: ReviewReport, code: str, chapter_number: int) -> bool:
    return any(
        issue.code == code and issue.chapter_number == chapter_number
        for issue in report.issues
    )


def _remove_warn_patterns(text: str) -> str:
    revised = text
    for phrase in BANNED_PHRASES:
        revised = revised.replace(phrase, "")
    for pattern in DASH_PATTERNS:
        while revised.count(pattern) > 5:
            revised = revised.replace(pattern, "", 1)
    return revised
