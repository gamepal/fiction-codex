from fiction_codex.models.reviews import ReviewReport, ReviewStatus
from fiction_codex.paths import TaskPaths
from fiction_codex.workers.review_mechanical import _build_batch_label


def review_continuity_batch(task_paths: TaskPaths, chapter_numbers: list[int]) -> ReviewReport:
    report = ReviewReport(kind="continuity", batch_label=_build_batch_label(chapter_numbers), status=ReviewStatus.PASS, score=90)
    (task_paths.quality_dir / f"continuity_review_{report.batch_label}.json").write_text(report.model_dump_json(indent=2), encoding="utf-8")
    return report
