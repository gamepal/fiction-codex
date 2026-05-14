from fiction_codex.io.files import write_json, write_text
from fiction_codex.models.pipeline import ChapterStatus, TaskConfig
from fiction_codex.paths import TaskPaths
from fiction_codex.workers.word_budget import allocate_chapter_targets


_CANONICAL_MARKDOWN_DOCS = {
    "requirement_analysis.md": "# Requirement Analysis\n\n",
    "structure_design.md": "# Structure Design\n\n",
    "world_bible.md": "# World Bible\n\n",
    "char_profiles.md": "# Character Profiles\n\n",
    "plot_threads.md": "# Plot Threads\n\n",
    "chapter_summaries.md": "# Chapter Summaries\n\n",
}


def _planned_chapters(config: TaskConfig) -> list[dict[str, object]]:
    targets = allocate_chapter_targets(config)
    return [
        {
            "chapter_number": chapter_number,
            "title": "",
            "status": ChapterStatus.PLANNED.value,
            "deps": [] if chapter_number == 1 else [chapter_number - 1],
            "target_chars": targets[chapter_number],
        }
        for chapter_number in range(1, config.chapter_target + 1)
    ]


def _outline_volume_content(volume_number: int, chapter_target: int) -> str:
    start = ((volume_number - 1) * 15) + 1
    end = min(volume_number * 15, chapter_target)
    lines = [f"# Outline Volume {volume_number}", ""]

    for chapter_number in range(start, end + 1):
        deps = "none" if chapter_number == 1 else f"Ch {chapter_number - 1:03d}"
        lines.extend(
            [
                f"## Ch {chapter_number:03d}",
                f"- Deps: {deps}",
                "- Summary: TBD",
                "",
            ]
        )

    return "\n".join(lines)


def build_stage1_assets(config: TaskConfig, task_paths: TaskPaths) -> None:
    task_paths.ensure_dirs()

    for filename, content in _CANONICAL_MARKDOWN_DOCS.items():
        write_text(task_paths.documents_dir / filename, content)
    for volume_number in range(1, 5):
        write_text(
            task_paths.documents_dir / f"outline_vol_{volume_number}.md",
            _outline_volume_content(volume_number, config.chapter_target),
        )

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
            "chapters": _planned_chapters(config),
        },
    )
    write_json(
        task_paths.batch_state_path,
        {
            "batches": [],
        },
    )
    write_json(task_paths.foreshadowing_deps_path, {"foreshadowing": []})
    write_json(task_paths.rhythm_log_path, {"chapters": []})
