from pathlib import Path

from fiction_codex.paths import TaskPaths
from fiction_codex.workers.assembler import assemble_final_markdown
from fiction_codex.workers.constraints import build_constraints
from fiction_codex.workers.exporter import export_docx_bundle
from fiction_codex.workers.extractor import extract_assets
from fiction_codex.workers.ingestor import ingest_txt
from fiction_codex.workers.planner import build_plan_bundle
from fiction_codex.workers.review_continuity import review_continuity_batch
from fiction_codex.workers.review_mechanical import review_mechanical_batch
from fiction_codex.workers.review_style import review_style_batch
from fiction_codex.workers.writer import write_batch


def run_pipeline(task_root: Path, source_txt: Path, book_title: str) -> None:
    task_paths = TaskPaths.from_root(task_root)
    task_paths.ensure_dirs()
    ingest_txt(source_txt=source_txt, task_paths=task_paths)
    extract_assets(book_title=book_title, task_paths=task_paths)
    build_plan_bundle(book_title=book_title, task_paths=task_paths)
    build_constraints(task_paths=task_paths)
    for batch_start in range(1, 61, 3):
        batch_end = min(batch_start + 2, 60)
        chapter_numbers = list(range(batch_start, batch_end + 1))
        write_batch(
            book_title=book_title,
            batch_start=batch_start,
            batch_end=batch_end,
            task_paths=task_paths,
        )
        review_mechanical_batch(task_paths=task_paths, chapter_numbers=chapter_numbers)
        review_style_batch(task_paths=task_paths, chapter_numbers=chapter_numbers)
        review_continuity_batch(task_paths=task_paths, chapter_numbers=chapter_numbers)
    final_md = assemble_final_markdown(book_title=book_title, task_paths=task_paths, chapter_count=60)
    export_docx_bundle(book_title=book_title, task_paths=task_paths, final_md=final_md)
