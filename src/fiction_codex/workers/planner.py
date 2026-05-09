from fiction_codex.io.files import write_text
from fiction_codex.paths import TaskPaths
from fiction_codex.workers.constraints import build_constraints


def build_plan_bundle(book_title: str, task_paths: TaskPaths) -> None:
    write_text(task_paths.root / "plan.md", f"# {book_title} plan\n")
    write_text(task_paths.root / f"{book_title}.outline.md", f"# {book_title} outline\n")
    for volume in range(1, 6):
        write_text(task_paths.root / f"{book_title}.outline_vol{volume}.md", f"# volume {volume}\n")
    build_constraints(task_paths)
