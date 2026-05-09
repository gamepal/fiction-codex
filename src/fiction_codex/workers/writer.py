from fiction_codex.io.files import write_text
from fiction_codex.io.markdown import chapter_front_matter
from fiction_codex.paths import TaskPaths


def write_batch(
    book_title: str,
    batch_start: int,
    batch_end: int,
    task_paths: TaskPaths,
) -> None:
    for chapter_number in range(batch_start, batch_end + 1):
        volume_number = ((chapter_number - 1) // 12) + 1
        content = (
            chapter_front_matter(chapter_number, volume_number)
            + f"# 第{chapter_number:02d}章\n\n"
            + "这里是自动生成章节占位正文。\n"
        )
        write_text(
            task_paths.chapters_dir / f"{book_title}.ch{chapter_number:02d}.md",
            content,
        )
