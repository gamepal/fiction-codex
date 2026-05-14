import re

from fiction_codex.models.reviews import ReviewIssue, ReviewReport, ReviewStatus
from fiction_codex.paths import TaskPaths


BANNED_PHRASES = (
    "某种",
    "微微",
    "嘴角微微",
    "不由自主",
    "空气仿佛凝固",
    "气氛一时之间",
)
ENGLISH_LEAK_RE = re.compile(r"[A-Za-z]{2,}")
DASH_DENSITY_THRESHOLD = 5


def run_quality_gate(task_paths: TaskPaths, batch_id: int, chapter_numbers: list[int]) -> ReviewReport:
    issues: list[ReviewIssue] = []

    for chapter_number in chapter_numbers:
        chapter_path = task_paths.chapter_path(chapter_number)
        chapter_label = f"chapter_{chapter_number:03d}"
        if not chapter_path.exists():
            issues.append(
                ReviewIssue(
                    code="missing-chapter",
                    message=f"Missing canonical chapter file: {chapter_path.name}",
                    severity=ReviewStatus.FAIL,
                    chapter=chapter_label,
                    chapter_number=chapter_number,
                )
            )
            continue

        text = chapter_path.read_text(encoding="utf-8")
        if ENGLISH_LEAK_RE.search(text):
            issues.append(
                ReviewIssue(
                    code="english-leak",
                    message="Found unapproved English text",
                    severity=ReviewStatus.FAIL,
                    chapter=chapter_label,
                    chapter_number=chapter_number,
                )
            )

        for phrase in BANNED_PHRASES:
            if phrase in text:
                issues.append(
                    ReviewIssue(
                        code="banned-phrase",
                        message=f"Found banned phrase: {phrase}",
                        severity=ReviewStatus.WARN,
                        chapter=chapter_label,
                        chapter_number=chapter_number,
                    )
                )

        dash_count = text.count("——")
        dash_density = dash_count / max(len(text) / 1000, 1)
        if dash_density > DASH_DENSITY_THRESHOLD:
            issues.append(
                ReviewIssue(
                    code="dash-density",
                    message="Em dash density exceeds threshold",
                    severity=ReviewStatus.WARN,
                    chapter=chapter_label,
                    chapter_number=chapter_number,
                )
            )

    status = _status_for_issues(issues)
    report = ReviewReport(
        kind="quality",
        batch_label=f"batch_{batch_id:03d}",
        status=status,
        score=_score_for_status(status),
        issues=issues,
    )
    task_paths.quality_dir.mkdir(parents=True, exist_ok=True)
    report_path = task_paths.quality_dir / f"quality_report_{report.batch_label}.json"
    report_path.write_text(report.model_dump_json(indent=2), encoding="utf-8")
    return report


def _status_for_issues(issues: list[ReviewIssue]) -> ReviewStatus:
    if any(issue.severity == ReviewStatus.FAIL for issue in issues):
        return ReviewStatus.FAIL
    if issues:
        return ReviewStatus.WARN
    return ReviewStatus.PASS


def _score_for_status(status: ReviewStatus) -> int:
    if status == ReviewStatus.PASS:
        return 100
    if status == ReviewStatus.WARN:
        return 80
    return 0
