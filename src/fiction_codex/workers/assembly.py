from pathlib import Path

from fiction_codex.io.files import read_json, write_json, write_text
from fiction_codex.models.pipeline import ChapterStatus, TaskConfig
from fiction_codex.paths import TaskPaths


_FINAL_STATUSES = {
    ChapterStatus.ARCHIVED.value,
    ChapterStatus.NEEDS_HUMAN_REVIEW.value,
}
_REQUIRED_RHYTHM_FIELDS = {"chapter_number", "batch", "status", "actual_chars"}


def validate_final_state(task_paths: TaskPaths, chapter_target: int) -> None:
    completed = _read_required_json(task_paths.completed_chapters_path)
    chapters = completed.get("chapters", [])
    completed_chapters = [
        chapter for chapter in chapters if chapter.get("status") in _FINAL_STATUSES
    ]
    if len(completed_chapters) != chapter_target:
        raise RuntimeError(
            f"Expected {chapter_target} completed chapters, found {len(completed_chapters)}"
        )

    expected_numbers = set(range(1, chapter_target + 1))
    completed_numbers = {
        chapter.get("chapter_number")
        for chapter in completed_chapters
        if isinstance(chapter.get("chapter_number"), int)
    }
    if completed_numbers != expected_numbers:
        missing = sorted(expected_numbers - completed_numbers)
        raise RuntimeError(f"Missing completed chapter state: {_format_numbers(missing)}")

    missing_files = [
        chapter_number
        for chapter_number in range(1, chapter_target + 1)
        if not task_paths.chapter_path(chapter_number).exists()
    ]
    if missing_files:
        raise RuntimeError(f"Missing chapter files: {_format_numbers(missing_files)}")

    rhythm_log = _read_required_json(task_paths.rhythm_log_path)
    rhythm_entries = rhythm_log.get("chapters", [])
    if len(rhythm_entries) != chapter_target:
        raise RuntimeError(
            f"Expected {chapter_target} rhythm entries, found {len(rhythm_entries)}"
        )

    for entry in rhythm_entries:
        if not isinstance(entry, dict) or not _REQUIRED_RHYTHM_FIELDS.issubset(entry):
            raise RuntimeError("Rhythm entry missing required fields")

    rhythm_numbers = {
        entry.get("chapter_number")
        for entry in rhythm_entries
        if isinstance(entry.get("chapter_number"), int)
    }
    if rhythm_numbers != expected_numbers:
        missing = sorted(expected_numbers - rhythm_numbers)
        raise RuntimeError(f"Missing rhythm entries: {_format_numbers(missing)}")

    registry_path = task_paths.documents_dir / "foreshadowing_registry.json"
    if registry_path.exists():
        registry = read_json(registry_path)
        unclosed = [
            item
            for item in _registry_items(registry)
            if item.get("status") != "CLOSED"
        ]
        if unclosed:
            statuses = sorted({str(item.get("status", "UNKNOWN")) for item in unclosed})
            if statuses == ["DANGLING"]:
                raise RuntimeError(f"Dangling foreshadowing items: {len(unclosed)}")
            raise RuntimeError(f"Unclosed foreshadowing items: {len(unclosed)}")


def assemble_final_text(config: TaskConfig, task_paths: TaskPaths) -> Path:
    validate_final_state(task_paths=task_paths, chapter_target=config.chapter_target)

    chapter_texts = [
        _chapter_section(chapter_number, task_paths.chapter_path(chapter_number))
        for chapter_number in range(1, config.chapter_target + 1)
    ]
    final_text = "\n\n".join(chapter_texts) + "\n"
    write_text(task_paths.final_text_path, final_text)

    char_count = sum(
        len(task_paths.chapter_path(chapter_number).read_text(encoding="utf-8"))
        for chapter_number in range(1, config.chapter_target + 1)
    )
    write_json(
        task_paths.quality_dir / "final_validation.json",
        {
            "chapter_count": config.chapter_target,
            "char_count": char_count,
            "target_min_chars": config.target_min_chars,
            "target_max_chars": config.target_max_chars,
            "char_count_status": (
                "PASS"
                if config.target_min_chars <= char_count <= config.target_max_chars
                else "WARN"
            ),
        },
    )
    return task_paths.final_text_path


def _read_required_json(path: Path) -> dict:
    if not path.exists():
        raise RuntimeError(f"Missing required state file: {path}")
    data = read_json(path)
    if not isinstance(data, dict):
        raise RuntimeError(f"Invalid state file: {path}")
    return data


def _registry_items(registry: dict) -> list[dict]:
    items = registry.get("items", registry.get("foreshadowing", []))
    if not isinstance(items, list):
        return []
    return [item for item in items if isinstance(item, dict)]


def _chapter_section(chapter_number: int, chapter_path: Path) -> str:
    chapter_text = chapter_path.read_text(encoding="utf-8").rstrip()
    return f"===== Chapter {chapter_number:03d} =====\n{chapter_text}"


def _format_numbers(numbers: list[int]) -> str:
    if not numbers:
        return "none"
    return ", ".join(f"{number:03d}" for number in numbers)
