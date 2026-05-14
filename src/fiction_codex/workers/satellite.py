from pydantic import ValidationError

from fiction_codex.io.files import read_json, write_json
from fiction_codex.models.pipeline import ChapterRecord, ChapterStatus
from fiction_codex.models.reviews import ReviewReport, ReviewStatus
from fiction_codex.paths import TaskPaths


def update_satellites(
    task_paths: TaskPaths,
    batch_id: int,
    chapter_numbers: list[int],
    needs_human_review: bool,
) -> ReviewReport:
    completed = _read_json_or_default(task_paths.completed_chapters_path, {"chapters": []})
    target_status = (
        ChapterStatus.NEEDS_HUMAN_REVIEW.value
        if needs_human_review
        else ChapterStatus.ARCHIVED.value
    )

    records_by_number = {
        record.get("chapter_number"): record
        for record in completed.get("chapters", [])
        if isinstance(record.get("chapter_number"), int)
    }

    for chapter_number in chapter_numbers:
        if chapter_number not in records_by_number:
            raise RuntimeError(f"Missing chapter state: {chapter_number:03d}")
        if not task_paths.chapter_path(chapter_number).exists():
            raise RuntimeError(f"Missing chapter file: {chapter_number:03d}")

    rhythm = _read_json_or_default(task_paths.rhythm_log_path, {"chapters": []})
    rhythm_entries = []
    for chapter_number in chapter_numbers:
        record = records_by_number[chapter_number]
        chapter_path = task_paths.chapter_path(chapter_number)
        actual_chars = len(chapter_path.read_text(encoding="utf-8"))
        record["status"] = target_status
        record["actual_chars"] = actual_chars
        record["needs_human_review"] = needs_human_review
        _validate_chapter_record(record, chapter_number)
        rhythm_entries.append(
            {
                "chapter_number": chapter_number,
                "batch": batch_id,
                "status": target_status,
                "actual_chars": actual_chars,
            }
        )

    rhythm.setdefault("chapters", []).extend(rhythm_entries)
    write_json(task_paths.completed_chapters_path, completed)
    write_json(task_paths.rhythm_log_path, rhythm)

    report = ReviewReport(
        kind="satellite",
        batch_label=f"batch_{batch_id:03d}",
        status=ReviewStatus.PASS,
        score=100,
        summary="Satellite state updated.",
    )
    write_json(task_paths.quality_dir / f"satellite_review_batch_{batch_id:03d}.json", report.model_dump(mode="json"))
    return report


def _read_json_or_default(path, default: dict) -> dict:
    if not path.exists():
        return default
    return read_json(path)


def _validate_chapter_record(record: dict, chapter_number: int) -> None:
    try:
        ChapterRecord.model_validate(record)
    except ValidationError as exc:
        raise RuntimeError(f"Invalid chapter state: {chapter_number:03d}") from exc
