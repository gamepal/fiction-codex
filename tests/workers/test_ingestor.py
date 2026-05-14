from pathlib import Path

from fiction_codex.io.files import read_json
from fiction_codex.paths import TaskPaths
from fiction_codex.workers.ingestor import ingest_txt


def test_ingest_preserves_original_and_creates_index(tmp_path: Path) -> None:
    source = tmp_path / "source.txt"
    source.write_bytes("第一章 起风了\r\n正文A\r\n\r\n第二章 夜雨\r正文B".encode("utf-8"))
    cleaned = "第一章 起风了\n正文A\n第二章 夜雨\n正文B"
    paths = TaskPaths.from_root(tmp_path / "task")
    paths.ensure_dirs()

    result = ingest_txt(source_txt=source, task_paths=paths)

    assert paths.original_source_path.read_bytes() == source.read_bytes()
    assert paths.cleaned_source_path.read_text(encoding="utf-8") == cleaned
    index = read_json(paths.source_index_path)
    assert index["source_name"] == "source.txt"
    assert index["chapter_count"] == 2
    assert index["total_chars"] == len(cleaned)
    assert index["chapters"][0]["number"] == 1
    assert index["chapters"][0]["title"] == "第一章 起风了"
    assert index["chapters"][0]["body"] == "正文A"
    assert index["chapters"][0]["char_count"] == len("正文A")
    assert index["chapters"][1]["body"] == "正文B"
    assert index["chapters"][1]["char_count"] == len("正文B")
    assert result.chapter_count == 2


def test_ingest_detects_indented_and_spaced_chapter_headings(tmp_path: Path) -> None:
    source = tmp_path / "source.txt"
    source.write_text(
        "\u3000\u3000第一万章 风起\n正文A\n  第 1 章 夜雨\n正文B",
        encoding="utf-8",
    )
    paths = TaskPaths.from_root(tmp_path / "task")
    paths.ensure_dirs()

    result = ingest_txt(source_txt=source, task_paths=paths)

    index = read_json(paths.source_index_path)
    assert result.chapter_count == 2
    assert index["chapter_count"] == 2
    assert index["chapters"][0]["title"] == "第一万章 风起"
    assert index["chapters"][0]["body"] == "正文A"
    assert index["chapters"][1]["title"] == "第 1 章 夜雨"
    assert index["chapters"][1]["number"] == 1
    assert index["chapters"][1]["body"] == "正文B"
