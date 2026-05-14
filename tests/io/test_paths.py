from pathlib import Path

from fiction_codex.io.files import read_json, read_text, write_json, write_text
from fiction_codex.paths import TaskPaths


def test_task_paths_create_prd_directories(tmp_path: Path) -> None:
    paths = TaskPaths.from_root(tmp_path / "task")
    paths.ensure_dirs()

    assert paths.root.exists()
    assert paths.state_dir.exists()
    assert paths.research_dir.exists()
    assert paths.documents_dir.exists()
    assert paths.tracking_dir.exists()
    assert paths.chapters_dir.exists()
    assert paths.quality_dir.exists()
    assert paths.logs_dir.exists()


def test_task_paths_expose_canonical_files(tmp_path: Path) -> None:
    paths = TaskPaths.from_root(tmp_path / "task")

    assert paths.config_path == tmp_path / "task" / "config.json"
    assert paths.pipeline_state_path == tmp_path / "task" / "state" / "pipeline_state.json"
    assert paths.completed_chapters_path == tmp_path / "task" / "state" / "completed_chapters.json"
    assert paths.batch_state_path == tmp_path / "task" / "state" / "batch_state.json"
    assert paths.original_source_path == tmp_path / "task" / "research" / "source.original.txt"
    assert paths.cleaned_source_path == tmp_path / "task" / "research" / "source.cleaned.txt"
    assert paths.source_index_path == tmp_path / "task" / "research" / "source_index.json"
    assert paths.rhythm_log_path == tmp_path / "task" / "tracking" / "rhythm_log.json"
    assert paths.foreshadowing_deps_path == tmp_path / "task" / "tracking" / "foreshadowing_deps.json"
    assert paths.final_text_path == tmp_path / "task" / "novel_final.txt"
    assert paths.chapter_path(1).name == "chapter_001.txt"
    assert paths.handoff_path(1) == tmp_path / "task" / "tracking" / "handoff_batch_001.md"


def test_utf8_file_helpers_round_trip_chinese_content(tmp_path: Path) -> None:
    text_path = tmp_path / "nested" / "chapter.txt"
    json_path = tmp_path / "nested" / "metadata.json"

    write_text(text_path, "第一章 起风了")
    write_json(json_path, {"title": "演示小说", "tags": ["修真", "复写"]})

    assert read_text(text_path) == "第一章 起风了"
    assert read_json(json_path) == {"title": "演示小说", "tags": ["修真", "复写"]}


def test_write_text_uses_lf_newlines(tmp_path: Path) -> None:
    path = tmp_path / "chapter.txt"

    write_text(path, "第一行\n第二行")

    content = path.read_bytes()
    assert b"\r\n" not in content
    assert b"\n" in content


def test_write_json_uses_lf_newlines(tmp_path: Path) -> None:
    path = tmp_path / "metadata.json"

    write_json(path, {"文本": "第一行\n第二行"})

    assert b"\r\n" not in path.read_bytes()
