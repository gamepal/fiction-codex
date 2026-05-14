from pathlib import Path

from fiction_codex.io.files import write_text
from fiction_codex.paths import TaskPaths


def assemble_final_markdown(book_title: str, task_paths: TaskPaths, chapter_count: int) -> Path:
    chunks: list[str] = [f"# {book_title}_复写版\n"]
    for chapter_number in range(1, chapter_count + 1):
        chunks.append((task_paths.chapters_dir / f"{book_title}.ch{chapter_number:02d}.md").read_text(encoding="utf-8"))
    output_path = task_paths.assembly_dir / f"{book_title}_复写版.final.md"
    write_text(output_path, "\n\n".join(chunks))
    return output_path
