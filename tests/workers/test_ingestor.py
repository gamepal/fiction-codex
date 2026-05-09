import json
from pathlib import Path

import pytest

from fiction_codex.paths import TaskPaths
from fiction_codex.workers.ingestor import ingest_txt


def test_ingest_txt_writes_cleaned_text_and_index(tmp_path: Path) -> None:
    source_txt = tmp_path / "sample.txt"
    source_txt.write_text("第一章 起风了\n正文A\n\n第二章 夜雨\n正文B", encoding="utf-8")

    task_paths = TaskPaths.from_root(tmp_path / "task")
    task_paths.ensure_dirs()

    result = ingest_txt(source_txt=source_txt, task_paths=task_paths)

    assert result.chapter_count == 2
    cleaned_path = task_paths.research_dir.joinpath("source.cleaned.txt")
    index_path = task_paths.research_dir.joinpath("source_index.json")

    assert cleaned_path.exists()
    assert index_path.exists()
    assert cleaned_path.read_text(encoding="utf-8") == "第一章 起风了\n正文A\n第二章 夜雨\n正文B"
    assert json.loads(index_path.read_text(encoding="utf-8")) == {
        "source_name": "sample.txt",
        "chapter_count": 2,
        "total_chars": 22,
        "front_matter": "",
        "chapters": [
            {"title": "第一章 起风了", "body": "正文A"},
            {"title": "第二章 夜雨", "body": "正文B"},
        ],
    }


def test_ingest_txt_preserves_front_matter_in_index(tmp_path: Path) -> None:
    source_txt = tmp_path / "sample.txt"
    source_txt.write_text("序言\n楔子\n\n第一章 起风了\n正文A", encoding="utf-8")

    task_paths = TaskPaths.from_root(tmp_path / "task")
    task_paths.ensure_dirs()

    ingest_txt(source_txt=source_txt, task_paths=task_paths)

    index_payload = json.loads(
        task_paths.research_dir.joinpath("source_index.json").read_text(encoding="utf-8")
    )
    assert index_payload["front_matter"] == "序言\n楔子"
    assert index_payload["chapters"] == [{"title": "第一章 起风了", "body": "正文A"}]


def test_ingest_txt_raises_when_no_chapters_found(tmp_path: Path) -> None:
    source_txt = tmp_path / "sample.txt"
    source_txt.write_text("只有正文\n没有章节标题", encoding="utf-8")

    task_paths = TaskPaths.from_root(tmp_path / "task")
    task_paths.ensure_dirs()

    with pytest.raises(ValueError, match="No chapter headings found"):
        ingest_txt(source_txt=source_txt, task_paths=task_paths)


def test_ingest_txt_reads_committed_fixture(tmp_path: Path) -> None:
    fixture_path = Path("tests/fixtures/novels/sample_novel.txt")

    task_paths = TaskPaths.from_root(tmp_path / "task")
    task_paths.ensure_dirs()

    result = ingest_txt(source_txt=fixture_path, task_paths=task_paths)

    assert result.chapter_count == 2
    assert task_paths.research_dir.joinpath("source.cleaned.txt").read_text(encoding="utf-8") == (
        "第一章 起风了\n正文A\n第二章 夜雨\n正文B"
    )
