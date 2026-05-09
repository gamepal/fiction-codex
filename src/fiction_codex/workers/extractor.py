from fiction_codex.io.files import write_text
from fiction_codex.paths import TaskPaths


def extract_assets(book_title: str, task_paths: TaskPaths) -> None:
    write_text(task_paths.documents_dir / f"{book_title}.characters.md", "# 角色档案\n")
    write_text(task_paths.documents_dir / f"{book_title}.world.md", "# 世界设定\n")
    write_text(task_paths.documents_dir / f"{book_title}.foreshadowing.md", "# 伏笔注册表\n")
    write_text(task_paths.documents_dir / f"{book_title}.threads.md", "# 线索追踪\n")
    write_text(task_paths.documents_dir / f"{book_title}.chapter_summaries.md", "# 章节摘要\n")
