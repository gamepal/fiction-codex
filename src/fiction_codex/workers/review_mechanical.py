import re
from pathlib import Path

from fiction_codex.models.reviews import ReviewIssue, ReviewReport, ReviewStatus
from fiction_codex.paths import TaskPaths


def _normalize_chapter_numbers(chapter_numbers: list[int]) -> list[int]:
    if not chapter_numbers:
        raise ValueError("chapter_numbers must not be empty")
    return sorted(set(chapter_numbers))


def _build_batch_label(chapter_numbers: list[int]) -> str:
    normalized_numbers = _normalize_chapter_numbers(chapter_numbers)
    return f"ch{normalized_numbers[0]:02d}-{normalized_numbers[-1]:02d}"


def _resolve_chapter_path(task_paths: TaskPaths, chapter_number: int) -> Path:
    chapter_label = f"ch{chapter_number:02d}"
    matches = sorted(task_paths.chapters_dir.glob(f"*.{chapter_label}.md"))
    if not matches:
        raise ValueError(f"Missing chapter file for {chapter_label}")
    if len(matches) > 1:
        raise ValueError(f"Ambiguous chapter file for {chapter_label}: found {len(matches)} matches")
    return matches[0]


def review_mechanical_batch(task_paths: TaskPaths, chapter_numbers: list[int]) -> ReviewReport:
    normalized_numbers = _normalize_chapter_numbers(chapter_numbers)
    issues: list[ReviewIssue] = []
    for number in normalized_numbers:
        path = _resolve_chapter_path(task_paths=task_paths, chapter_number=number)
        text = path.read_text(encoding="utf-8")
        if re.search(r"[A-Za-z]{2,}", text):
            issues.append(ReviewIssue(code="english-leak", message="Found English text", chapter=f"ch{number:02d}"))
    report = ReviewReport(
        kind="mechanical",
        batch_label=_build_batch_label(normalized_numbers),
        status=ReviewStatus.FAIL if issues else ReviewStatus.PASS,
        issues=issues,
    )
    report_path = task_paths.quality_dir / f"quality_report_{report.batch_label}.json"
    report_path.write_text(report.model_dump_json(indent=2), encoding="utf-8")
    return report
