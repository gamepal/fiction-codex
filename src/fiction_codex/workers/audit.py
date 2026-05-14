import json
from datetime import UTC, datetime
from enum import Enum
from typing import Any

from fiction_codex.agents import AgentRequest, AgentResult
from fiction_codex.io.files import write_json
from fiction_codex.paths import TaskPaths


def write_pipeline_state(
    task_paths: TaskPaths,
    *,
    stage: Any,
    status: Any,
    current_batch: int | None = None,
    message: str = "",
    metadata: dict[str, Any] | None = None,
) -> None:
    write_json(
        task_paths.pipeline_state_path,
        {
            "stage": _value(stage),
            "status": _value(status),
            "current_batch": current_batch,
            "message": message,
            "metadata": metadata or {},
            "updated_at": _timestamp(),
        },
    )


def append_event(
    task_paths: TaskPaths,
    *,
    event: str,
    stage: Any,
    status: Any,
    message: str = "",
    metadata: dict[str, Any] | None = None,
) -> None:
    _append_jsonl(
        task_paths.logs_dir / "events.jsonl",
        {
            "timestamp": _timestamp(),
            "event": event,
            "stage": _value(stage),
            "status": _value(status),
            "message": message,
            "metadata": metadata or {},
        },
    )


def append_agent_call(
    task_paths: TaskPaths,
    *,
    request: AgentRequest,
    result: AgentResult,
) -> None:
    _append_jsonl(
        task_paths.logs_dir / "agent_calls.jsonl",
        {
            "timestamp": _timestamp(),
            "agent_name": request.agent_name,
            "task": request.task,
            "chapter": request.chapter,
            "metadata": request.metadata,
            "score": result.score,
            "output_chars": len(result.text),
        },
    )


def _append_jsonl(path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8", newline="\n") as file:
        file.write(json.dumps(payload, ensure_ascii=False, separators=(",", ":")))
        file.write("\n")


def _timestamp() -> str:
    return datetime.now(UTC).isoformat()


def _value(value: Any) -> Any:
    if isinstance(value, Enum):
        return value.value
    return value
