import json
import re
from pathlib import Path

from pydantic import BaseModel

from fiction_codex.io.files import write_text
from fiction_codex.paths import TaskPaths


class IngestResult(BaseModel):
    cleaned_path: str
    index_path: str
    chapter_count: int
    total_chars: int


def _split_chapters(text: str) -> tuple[str, list[dict[str, str]]]:
    pattern = r"(第[^\n]{1,20}章[^\n]*)"
    parts = re.split(pattern, text)
    front_matter = parts[0].strip() if parts else ""
    chapters: list[dict[str, str]] = []
    for index in range(1, len(parts), 2):
        title = parts[index].strip()
        body = parts[index + 1].strip() if index + 1 < len(parts) else ""
        chapters.append({"title": title, "body": body})
    return front_matter, chapters


def ingest_txt(source_txt: Path, task_paths: TaskPaths) -> IngestResult:
    raw = source_txt.read_text(encoding="utf-8").replace("\r\n", "\n").strip()
    cleaned = "\n".join(line.rstrip() for line in raw.splitlines() if line.strip())
    front_matter, chapters = _split_chapters(cleaned)
    if not chapters:
        raise ValueError(f"No chapter headings found in {source_txt}")

    cleaned_path = task_paths.research_dir / "source.cleaned.txt"
    index_path = task_paths.research_dir / "source_index.json"
    write_text(cleaned_path, cleaned)
    index_path.write_text(
        json.dumps(
            {
                "source_name": source_txt.name,
                "chapter_count": len(chapters),
                "total_chars": len(cleaned),
                "front_matter": front_matter,
                "chapters": chapters,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    return IngestResult(
        cleaned_path=str(cleaned_path),
        index_path=str(index_path),
        chapter_count=len(chapters),
        total_chars=len(cleaned),
    )
