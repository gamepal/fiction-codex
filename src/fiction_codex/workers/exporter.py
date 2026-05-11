from pathlib import Path

from docx import Document

from fiction_codex.paths import TaskPaths


def export_docx_bundle(book_title: str, task_paths: TaskPaths, final_md: Path) -> None:
    markdown_text = final_md.read_text(encoding="utf-8")
    for suffix in ("", "_精修版"):
        document = Document()
        for line in markdown_text.splitlines():
            if line.startswith("# "):
                document.add_heading(line[2:], level=1)
            elif line.startswith("## "):
                document.add_heading(line[3:], level=2)
            elif line.strip():
                document.add_paragraph(line)
        output = task_paths.assembly_dir / f"{book_title}_复写版{suffix}.docx"
        document.save(output)
