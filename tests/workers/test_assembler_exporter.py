from pathlib import Path

from fiction_codex.paths import TaskPaths
from fiction_codex.workers.assembler import assemble_final_markdown
from fiction_codex.workers.exporter import export_docx_bundle


def test_assemble_and_export_docx(tmp_path: Path) -> None:
    task_paths = TaskPaths.from_root(tmp_path / "task")
    task_paths.ensure_dirs()
    for number in range(1, 4):
        task_paths.chapters_dir.joinpath(f"修罗剑神.ch{number:02d}.md").write_text(f"# 第{number}章\n\n正文\n", encoding="utf-8")

    final_md = assemble_final_markdown("修罗剑神", task_paths, chapter_count=3)
    export_docx_bundle("修罗剑神", task_paths, final_md)

    assert final_md.exists()
    assert task_paths.assembly_dir.joinpath("修罗剑神_复写版.docx").exists()
    assert task_paths.assembly_dir.joinpath("修罗剑神_复写版_精修版.docx").exists()
