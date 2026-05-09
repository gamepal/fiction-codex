import json

from fiction_codex.io.files import write_text
from fiction_codex.paths import TaskPaths


def build_constraints(task_paths: TaskPaths) -> None:
    write_text(task_paths.documents_dir / "style_rules.md", "# style rules\n")
    write_text(
        task_paths.documents_dir / "chapter_contracts.json",
        json.dumps({"chapters": [{"chapter": 1, "goal": "setup conflict"}]}, ensure_ascii=False, indent=2),
    )
    write_text(
        task_paths.documents_dir / "review_rubrics.json",
        json.dumps({"mechanical": {"word_count": [1800, 2400]}}, ensure_ascii=False, indent=2),
    )
