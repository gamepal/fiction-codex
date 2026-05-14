from dataclasses import dataclass

from fiction_codex.io.files import read_json, write_json
from fiction_codex.models.pipeline import ChapterStatus, TaskConfig
from fiction_codex.paths import TaskPaths


@dataclass(frozen=True)
class WordBudgetResult:
    possible: bool
    reason: str = ""


def resolved_target_total_chars(config: TaskConfig) -> int:
    if config.target_total_chars is not None:
        return config.target_total_chars
    default = config.chapter_target * 1500
    return min(max(default, config.target_min_chars), config.target_max_chars)


def allocate_chapter_targets(config: TaskConfig) -> dict[int, int]:
    total = resolved_target_total_chars(config)
    base = total // config.chapter_target
    remainder = total % config.chapter_target
    targets: dict[int, int] = {}
    for chapter_number in range(1, config.chapter_target + 1):
        target = base + (1 if chapter_number <= remainder else 0)
        targets[chapter_number] = _clamp(
            target,
            config.chapter_min_chars,
            config.chapter_max_chars,
        )
    delta = total - sum(targets.values())
    _distribute_delta(targets, delta, config.chapter_min_chars, config.chapter_max_chars)
    return targets


def rebalance_remaining_targets(
    *,
    config: TaskConfig,
    task_paths: TaskPaths,
) -> WordBudgetResult:
    state = read_json(task_paths.completed_chapters_path)
    chapters = state.get("chapters", [])
    completed = [
        chapter
        for chapter in chapters
        if chapter.get("status")
        in {
            ChapterStatus.ARCHIVED.value,
            ChapterStatus.NEEDS_HUMAN_REVIEW.value,
        }
    ]
    remaining = [
        chapter
        for chapter in chapters
        if chapter.get("status")
        not in {
            ChapterStatus.ARCHIVED.value,
            ChapterStatus.NEEDS_HUMAN_REVIEW.value,
        }
    ]
    completed_chars = sum(int(chapter.get("actual_chars") or 0) for chapter in completed)
    if not remaining:
        if config.target_min_chars <= completed_chars <= config.target_max_chars:
            return WordBudgetResult(True)
        return WordBudgetResult(False, "completed chapters are outside target range")

    target_remaining = resolved_target_total_chars(config) - completed_chars
    min_possible = len(remaining) * config.chapter_min_chars
    max_possible = len(remaining) * config.chapter_max_chars
    if target_remaining < min_possible:
        return WordBudgetResult(
            False,
            "remaining chapters cannot reduce enough to reach target",
        )
    if target_remaining > max_possible:
        return WordBudgetResult(False, "remaining chapters cannot reach target")
    base = target_remaining // len(remaining)
    remainder = target_remaining % len(remaining)
    for index, chapter in enumerate(remaining):
        chapter["target_chars"] = _clamp(
            base + (1 if index < remainder else 0),
            config.chapter_min_chars,
            config.chapter_max_chars,
        )
    delta = target_remaining - sum(int(chapter["target_chars"]) for chapter in remaining)
    _distribute_record_delta(
        remaining,
        delta,
        config.chapter_min_chars,
        config.chapter_max_chars,
    )
    write_json(task_paths.completed_chapters_path, state)
    return WordBudgetResult(True)


def _clamp(value: int, lower: int, upper: int) -> int:
    return max(lower, min(upper, value))


def _distribute_delta(targets: dict[int, int], delta: int, lower: int, upper: int) -> None:
    direction = 1 if delta > 0 else -1
    remaining = abs(delta)
    while remaining:
        changed = False
        for chapter_number in targets:
            candidate = targets[chapter_number] + direction
            if lower <= candidate <= upper:
                targets[chapter_number] = candidate
                remaining -= 1
                changed = True
                if remaining == 0:
                    return
        if not changed:
            return


def _distribute_record_delta(
    records: list[dict],
    delta: int,
    lower: int,
    upper: int,
) -> None:
    direction = 1 if delta > 0 else -1
    remaining = abs(delta)
    while remaining:
        changed = False
        for record in records:
            candidate = int(record["target_chars"]) + direction
            if lower <= candidate <= upper:
                record["target_chars"] = candidate
                remaining -= 1
                changed = True
                if remaining == 0:
                    return
        if not changed:
            return
