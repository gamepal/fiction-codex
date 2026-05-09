import json

from fiction_codex.io.files import write_text
from fiction_codex.paths import TaskPaths

STYLE_RULES_FILENAME = "style_rules.md"
CHAPTER_CONTRACTS_FILENAME = "chapter_contracts.json"
REVIEW_RUBRICS_FILENAME = "review_rubrics.json"

STYLE_RULES_CONTENT = "# style rules\n"
CHAPTER_CONTRACTS_PAYLOAD = {"chapters": [{"chapter": 1, "goal": "setup conflict"}]}
REVIEW_RUBRICS_PAYLOAD = {"mechanical": {"word_count": [1800, 2400]}}


def build_constraints(task_paths: TaskPaths) -> None:
    write_text(task_paths.documents_dir / STYLE_RULES_FILENAME, STYLE_RULES_CONTENT)
    write_text(
        task_paths.documents_dir / CHAPTER_CONTRACTS_FILENAME,
        json.dumps(CHAPTER_CONTRACTS_PAYLOAD, ensure_ascii=False, indent=2),
    )
    write_text(
        task_paths.documents_dir / REVIEW_RUBRICS_FILENAME,
        json.dumps(REVIEW_RUBRICS_PAYLOAD, ensure_ascii=False, indent=2),
    )
