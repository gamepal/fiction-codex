from pathlib import Path

from fiction_codex.io.files import write_text
from fiction_codex.paths import TaskPaths

ASSET_STUBS: dict[str, str] = {
    "characters.md": "# 角色档案\n",
    "world.md": "# 世界设定\n",
    "foreshadowing.md": "# 伏笔注册表\n",
    "threads.md": "# 线索追踪\n",
    "chapter_summaries.md": "# 章节摘要\n",
}


def asset_path(task_paths: TaskPaths, book_title: str, suffix: str) -> Path:
    return task_paths.documents_dir / f"{book_title}.{suffix}"


def extract_assets(book_title: str, task_paths: TaskPaths) -> None:
    for suffix, content in ASSET_STUBS.items():
        write_text(asset_path(task_paths, book_title, suffix), content)
