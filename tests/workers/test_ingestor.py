import json
from pathlib import Path

from fiction_codex.paths import TaskPaths
from fiction_codex.workers.ingestor import ingest_txt


def test_ingest_txt_writes_cleaned_text_and_index(tmp_path: Path) -> None:
    source_txt = tmp_path / "sample.txt"
    source_txt.write_text("第一章 起风了\n正文A\n\n第二章 夜雨\n正文B", encoding="utf-8")

    task_paths = TaskPaths.from_root(tmp_path / "task")
    task_paths.ensure_dirs()

    result = ingest_txt(source_txt=source_txt, task_paths=task_paths)

    assert result.chapter_count == 2
    assert task_paths.research_dir.joinpath("source.cleaned.txt").exists()
    assert task_paths.research_dir.joinpath("source_index.json").exists()


def test_ingest_txt_writes_expected_cleaned_text_and_index_payload(tmp_path: Path) -> None:
    source_txt = Path("tests/fixtures/novels/sample_novel.txt")
    task_paths = TaskPaths.from_root(tmp_path / "task")
    task_paths.ensure_dirs()

    result = ingest_txt(source_txt=source_txt, task_paths=task_paths)
    cleaned_path = task_paths.research_dir / "source.cleaned.txt"
    index_path = task_paths.research_dir / "source_index.json"

    assert result.chapter_count == 2
    assert cleaned_path.read_text(encoding="utf-8") == "第一章 起风了\n正文A\n第二章 夜雨\n正文B"
    assert json.loads(index_path.read_text(encoding="utf-8")) == {
        "source_name": "sample_novel.txt",
        "chapter_count": 2,
        "total_chars": 22,
        "chapters": [
            {"title": "第一章 起风了", "body": "正文A"},
            {"title": "第二章 夜雨", "body": "正文B"},
        ],
    }
