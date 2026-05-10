import json
import re

from fiction_codex.models.reviews import ReviewIssue, ReviewReport, ReviewStatus
from fiction_codex.paths import TaskPaths


def review_mechanical_batch(task_paths: TaskPaths, chapter_numbers: list[int]) -> ReviewReport:
    issues: list[ReviewIssue] = []
    for number in chapter_numbers:
        path = next(task_paths.chapters_dir.glob(f"*.ch{number:02d}.md"))
        text = path.read_text(encoding="utf-8")
        if re.search(r"[A-Za-z]{2,}", text):
            issues.append(ReviewIssue(code="english-leak", message="Found English text", chapter=f"ch{number:02d}"))
    report = ReviewReport(
        kind="mechanical",
        batch_label=f"ch{chapter_numbers[0]:02d}-{chapter_numbers[-1]:02d}",
        status=ReviewStatus.FAIL if issues else ReviewStatus.PASS,
        issues=issues,
    )
    report_path = task_paths.quality_dir / f"quality_report_{report.batch_label}.json"
    report_path.write_text(report.model_dump_json(indent=2), encoding="utf-8")
    return report
