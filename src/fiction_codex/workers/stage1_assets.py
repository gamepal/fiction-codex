from fiction_codex.io.files import write_json, write_text
from fiction_codex.models.pipeline import ChapterStatus, TaskConfig
from fiction_codex.paths import TaskPaths


_CANONICAL_MARKDOWN_DOCS = {
    "requirement_analysis.md": "# Requirement Analysis\n\n",
    "structure_design.md": "# Structure Design\n\n",
    "world_bible.md": "# World Bible\n\n",
    "char_profiles.md": "# Character Profiles\n\n",
    "plot_threads.md": "# Plot Threads\n\n",
    "chapter_summaries.md": "# Chapter Summaries\n\n",
    "outline_vol_1.md": "# Outline Volume 1\n\n",
    "outline_vol_2.md": "# Outline Volume 2\n\n",
    "outline_vol_3.md": "# Outline Volume 3\n\n",
    "outline_vol_4.md": "# Outline Volume 4\n\n",
}


def _planned_chapters(chapter_target: int) -> list[dict[str, object]]:
    return [
        {
            "chapter_number": chapter_number,
            "title": "",
            "status": ChapterStatus.PLANNED.value,
            "deps": [] if chapter_number == 1 else [chapter_number - 1],
        }
        for chapter_number in range(1, chapter_target + 1)
    ]


def build_stage1_assets(config: TaskConfig, task_paths: TaskPaths) -> None:
    task_paths.ensure_dirs()

    for filename, content in _CANONICAL_MARKDOWN_DOCS.items():
        write_text(task_paths.documents_dir / filename, content)

    write_json(
        task_paths.documents_dir / "foreshadowing_registry.json",
        {
            "book_title": config.book_title,
            "foreshadowing": [],
        },
    )
    write_json(
        task_paths.completed_chapters_path,
        {
            "chapter_count": config.chapter_target,
            "chapters": _planned_chapters(config.chapter_target),
        },
    )
    write_json(
        task_paths.batch_state_path,
        {
            "current_batch": None,
            "batches": [],
        },
    )
    write_json(task_paths.foreshadowing_deps_path, {"foreshadowing": []})
    write_json(task_paths.rhythm_log_path, {"chapters": []})
