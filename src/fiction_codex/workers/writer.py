from collections.abc import Sequence

from fiction_codex.agents import AgentBackend, AgentRequest
from fiction_codex.io.files import read_json, write_json, write_text
from fiction_codex.models.pipeline import ChapterStatus, TaskConfig
from fiction_codex.paths import TaskPaths
from fiction_codex.workers.audit import append_agent_call, append_agent_failure


def write_batch(
    config: TaskConfig,
    task_paths: TaskPaths,
    chapter_numbers: Sequence[int],
    backend: AgentBackend,
) -> None:
    state = read_json(task_paths.completed_chapters_path)
    records_by_chapter = {
        record["chapter_number"]: record for record in state.get("chapters", [])
    }

    for chapter_number in chapter_numbers:
        record = records_by_chapter[chapter_number]
        record["status"] = ChapterStatus.DRAFTING.value
        write_json(task_paths.completed_chapters_path, state)

        request = AgentRequest(
            agent_name="writer",
            task="draft_chapter",
            chapter=chapter_number,
            metadata={
                "book_title": config.book_title,
                "chapter_number": chapter_number,
                "chapter_title": record.get("title", ""),
                "target_chars": record.get("target_chars"),
                "chapter_min_chars": config.chapter_min_chars,
                "chapter_max_chars": config.chapter_max_chars,
            },
        )
        try:
            result = backend.complete(request)
        except Exception as exc:
            append_agent_failure(task_paths=task_paths, request=request, error=exc)
            raise
        append_agent_call(task_paths=task_paths, request=request, result=result)
        chapter_path = task_paths.chapter_path(chapter_number)
        write_text(chapter_path, result.text)

        record["status"] = ChapterStatus.REVIEWING.value
        record["actual_chars"] = len(result.text)
        if "char_count" in record:
            record["char_count"] = len(result.text)
        if "draft_path" in record:
            record["draft_path"] = str(chapter_path)
        write_json(task_paths.completed_chapters_path, state)


def refresh_actual_chars(task_paths: TaskPaths, chapter_numbers: Sequence[int]) -> None:
    state = read_json(task_paths.completed_chapters_path)
    records_by_chapter = {
        record["chapter_number"]: record for record in state.get("chapters", [])
    }
    for chapter_number in chapter_numbers:
        chapter_path = task_paths.chapter_path(chapter_number)
        if chapter_path.exists() and chapter_number in records_by_chapter:
            records_by_chapter[chapter_number]["actual_chars"] = len(
                chapter_path.read_text(encoding="utf-8")
            )
    write_json(task_paths.completed_chapters_path, state)
