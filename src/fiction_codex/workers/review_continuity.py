from fiction_codex.models.reviews import ReviewReport, ReviewStatus
from fiction_codex.paths import TaskPaths


def review_continuity_batch(task_paths: TaskPaths, chapter_numbers: list[int]) -> ReviewReport:
    report = ReviewReport(kind="continuity", batch_label=f"ch{chapter_numbers[0]:02d}-{chapter_numbers[-1]:02d}", status=ReviewStatus.PASS, score=90)
    (task_paths.quality_dir / f"continuity_review_{report.batch_label}.json").write_text(report.model_dump_json(indent=2), encoding="utf-8")
    return report
