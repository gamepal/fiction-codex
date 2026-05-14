from collections.abc import Mapping
from typing import Any

from fiction_codex.agents import AgentBackend, DeterministicAgentBackend
from fiction_codex.backends.openai_compatible import OpenAICompatibleAgentBackend
from fiction_codex.llm_config import resolve_llm_config
from fiction_codex.models.pipeline import TaskConfig


def create_agent_backend(
    config: TaskConfig,
    *,
    environ: Mapping[str, str] | None = None,
    client: Any | None = None,
) -> AgentBackend:
    if config.backend == "deterministic":
        return DeterministicAgentBackend()
    return OpenAICompatibleAgentBackend(
        config=resolve_llm_config(config, environ=environ),
        client=client,
    )
