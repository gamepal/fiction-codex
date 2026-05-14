import os
from collections.abc import Mapping

from pydantic import BaseModel, ConfigDict, Field

from fiction_codex.models.pipeline import TaskConfig

KIMI_BASE_URL = "https://api.moonshot.cn/v1"
KIMI_API_KEY_ENV = "MOONSHOT_API_KEY"
KIMI_MODEL = "kimi-k2.6"


class ResolvedLLMConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    provider: str
    model: str
    base_url: str
    api_key_env: str
    api_key: str
    temperature: float | None = None
    max_completion_tokens: int | None = Field(default=None, ge=1)
    timeout_seconds: float = Field(default=60.0, gt=0)
    max_retries: int = Field(default=2, ge=0)
    thinking: str | None = None


def resolve_llm_config(
    config: TaskConfig,
    *,
    environ: Mapping[str, str] | None = None,
) -> ResolvedLLMConfig:
    env = os.environ if environ is None else environ
    if config.backend == "deterministic":
        raise RuntimeError("deterministic backend does not need LLM config")

    model = config.llm_model
    base_url = config.llm_base_url
    api_key_env = config.llm_api_key_env
    provider = config.backend

    if config.backend == "kimi":
        model = model or KIMI_MODEL
        base_url = base_url or KIMI_BASE_URL
        api_key_env = api_key_env or KIMI_API_KEY_ENV

    assert model is not None
    assert base_url is not None
    assert api_key_env is not None
    api_key = env.get(api_key_env)
    if not api_key:
        raise RuntimeError(f"Missing API key environment variable: {api_key_env}")

    return ResolvedLLMConfig(
        provider=provider,
        model=model,
        base_url=base_url,
        api_key_env=api_key_env,
        api_key=api_key,
        temperature=config.llm_temperature,
        max_completion_tokens=config.max_completion_tokens,
        timeout_seconds=config.llm_timeout_seconds,
        max_retries=config.llm_max_retries,
        thinking=config.llm_thinking,
    )
