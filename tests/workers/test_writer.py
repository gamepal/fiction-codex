from pathlib import Path

from fiction_codex.agents import AgentResult, DeterministicAgentBackend
from fiction_codex.io.files import read_json, write_json
from fiction_codex.models.pipeline import ChapterStatus, TaskConfig
from fiction_codex.paths import TaskPaths
from fiction_codex.workers.writer import write_batch


class CapturingBackend:
    def __init__(self) -> None:
        self.requests = []

    def complete(self, request):
        self.requests.append(request)
        return AgentResult(text="正文" * 600)


def test_write_batch_creates_prd_text_chapters_and_updates_state(tmp_path: Path) -> None:
    paths = TaskPaths.from_root(tmp_path / "task")
    paths.ensure_dirs()
    config = TaskConfig(
        task_dir=str(paths.root),
        source_txt="source.txt",
        book_title="演示小说",
    )
    write_json(
        paths.completed_chapters_path,
        {
            "chapters": [
                {
                    "chapter_number": chapter,
                    "title": f"第{chapter:03d}章",
                    "status": ChapterStatus.PLANNED.value,
                    "deps": [] if chapter == 1 else [chapter - 1],
                    "actual_chars": 0,
                    "needs_human_review": False,
                }
                for chapter in range(1, 61)
            ]
        },
    )

    write_batch(
        config=config,
        task_paths=paths,
        chapter_numbers=[1, 2],
        backend=DeterministicAgentBackend(),
    )

    assert paths.chapter_path(1).exists()
    assert paths.chapter_path(2).exists()
    assert "演示小说 第001章" in paths.chapter_path(1).read_text(encoding="utf-8")
    state = read_json(paths.completed_chapters_path)
    assert state["chapters"][0]["status"] == ChapterStatus.REVIEWING.value
    assert state["chapters"][1]["actual_chars"] > 0


def test_write_batch_passes_target_chars_to_backend(tmp_path: Path) -> None:
    paths = TaskPaths.from_root(tmp_path / "task")
    paths.ensure_dirs()
    config = TaskConfig(task_dir=str(paths.root), source_txt="source.txt", book_title="演示小说")
    backend = CapturingBackend()
    write_json(
        paths.completed_chapters_path,
        {
            "chapters": [
                {
                    "chapter_number": 1,
                    "title": "第一章",
                    "status": ChapterStatus.PLANNED.value,
                    "target_chars": 1500,
                    "deps": [],
                }
            ]
        },
    )

    write_batch(config=config, task_paths=paths, chapter_numbers=[1], backend=backend)

    metadata = backend.requests[0].metadata
    assert metadata["target_chars"] == 1500
    assert metadata["chapter_min_chars"] == 1100
    assert metadata["chapter_max_chars"] == 2500


def test_deterministic_backend_respects_target_chars(tmp_path: Path) -> None:
    paths = TaskPaths.from_root(tmp_path / "task")
    paths.ensure_dirs()
    config = TaskConfig(task_dir=str(paths.root), source_txt="source.txt", book_title="演示小说")
    write_json(
        paths.completed_chapters_path,
        {
            "chapters": [
                {
                    "chapter_number": 1,
                    "title": "第一章",
                    "status": ChapterStatus.PLANNED.value,
                    "target_chars": 1500,
                    "deps": [],
                }
            ]
        },
    )

    write_batch(
        config=config,
        task_paths=paths,
        chapter_numbers=[1],
        backend=DeterministicAgentBackend(),
    )

    assert 1100 <= len(paths.chapter_path(1).read_text(encoding="utf-8")) <= 2500
