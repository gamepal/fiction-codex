from fiction_codex.io.files import write_text
from fiction_codex.paths import TaskPaths


def write_handoff(
    task_paths: TaskPaths,
    batch_id: int,
    chapter_numbers: list[int],
    token_limit: int = 800,
):
    path = task_paths.handoff_path(batch_id)
    chapter_list = ", ".join(str(chapter_number) for chapter_number in chapter_numbers)
    sections = [
        f"# Handoff batch_{batch_id:03d}",
        "",
        f"Chapters: {chapter_list}",
        "",
        "## 角色弧 delta",
        "当前批次已完成归档检查；下一批应延续角色动机、关系压力和未结线索。",
        "",
        "## Continuity notes",
        "Preserve chapter ordering, backward dependencies, and rhythm log continuity.",
    ]
    text = _bound_by_token_limit("\n".join(sections) + "\n", token_limit)
    write_text(path, text)
    return path


def _bound_by_token_limit(text: str, token_limit: int) -> str:
    words = text.split()
    if len(words) < token_limit:
        return text
    return " ".join(words[: max(token_limit - 1, 0)])
