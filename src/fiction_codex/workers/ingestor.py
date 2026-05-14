import re
from pathlib import Path

from pydantic import BaseModel

from fiction_codex.io.files import write_json, write_text
from fiction_codex.paths import TaskPaths


class IngestResult(BaseModel):
    cleaned_path: str
    index_path: str
    chapter_count: int
    total_chars: int


_CHAPTER_HEADING = re.compile(
    r"^[ \t\u3000]*第\s*([一二三四五六七八九十百千万零〇两\d]+)\s*章[^\n]*$",
    re.MULTILINE,
)


def _normalize_source(text: str) -> str:
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    return "\n".join(line.rstrip() for line in normalized.split("\n") if line.strip())


def _chapter_number(raw_number: str, fallback: int) -> int:
    if raw_number.isdigit():
        return int(raw_number)
    return fallback


def _split_chapters(cleaned: str) -> list[dict[str, object]]:
    matches = list(_CHAPTER_HEADING.finditer(cleaned))
    chapters: list[dict[str, object]] = []

    for index, match in enumerate(matches):
        body_start = match.end()
        body_end = matches[index + 1].start() if index + 1 < len(matches) else len(cleaned)
        body = cleaned[body_start:body_end].strip("\n")
        title = match.group(0).strip()
        chapters.append(
            {
                "number": _chapter_number(match.group(1), index + 1),
                "title": title,
                "body": body,
                "char_count": len(body),
            }
        )

    return chapters


def ingest_txt(source_txt: Path, task_paths: TaskPaths) -> IngestResult:
    raw_bytes = source_txt.read_bytes()
    raw = raw_bytes.decode("utf-8")
    cleaned = _normalize_source(raw)
    chapters = _split_chapters(cleaned)

    task_paths.original_source_path.parent.mkdir(parents=True, exist_ok=True)
    task_paths.original_source_path.write_bytes(raw_bytes)
    write_text(task_paths.cleaned_source_path, cleaned)
    write_json(
        task_paths.source_index_path,
        {
            "source_name": source_txt.name,
            "chapter_count": len(chapters),
            "total_chars": len(cleaned),
            "chapters": chapters,
        },
    )

    return IngestResult(
        cleaned_path=str(task_paths.cleaned_source_path),
        index_path=str(task_paths.source_index_path),
        chapter_count=len(chapters),
        total_chars=len(cleaned),
    )
