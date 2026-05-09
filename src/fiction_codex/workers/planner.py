from pathlib import Path

from fiction_codex.io.files import write_text
from fiction_codex.paths import TaskPaths
from fiction_codex.workers.constraints import build_constraints

PLAN_FILENAME = "plan.md"
OUTLINE_FILENAME_TEMPLATE = "{book_title}.outline.md"
OUTLINE_VOLUME_FILENAME_TEMPLATE = "{book_title}.outline_vol{volume}.md"
OUTLINE_VOLUMES = range(1, 6)


def plan_path(task_paths: TaskPaths) -> Path:
    return task_paths.root / PLAN_FILENAME


def outline_path(task_paths: TaskPaths, book_title: str) -> Path:
    return task_paths.root / OUTLINE_FILENAME_TEMPLATE.format(book_title=book_title)


def volume_outline_path(task_paths: TaskPaths, book_title: str, volume: int) -> Path:
    return task_paths.root / OUTLINE_VOLUME_FILENAME_TEMPLATE.format(book_title=book_title, volume=volume)


def build_plan_bundle(book_title: str, task_paths: TaskPaths) -> None:
    write_text(plan_path(task_paths), f"# {book_title} plan\n")
    write_text(outline_path(task_paths, book_title), f"# {book_title} outline\n")
    for volume in OUTLINE_VOLUMES:
        write_text(volume_outline_path(task_paths, book_title, volume), f"# volume {volume}\n")
    build_constraints(task_paths)
