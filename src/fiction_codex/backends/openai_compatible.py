from time import perf_counter
from typing import Any

from fiction_codex.agents import AgentRequest, AgentResult
from fiction_codex.llm_config import ResolvedLLMConfig


class AgentBackendError(RuntimeError):
    def __init__(self, message: str, *, metadata: dict[str, object] | None = None) -> None:
        super().__init__(message)
        self.metadata = metadata or {}


class OpenAICompatibleAgentBackend:
    def __init__(self, *, config: ResolvedLLMConfig, client: Any | None = None) -> None:
        self.config = config
        self.client = client or self._build_client(config)

    def complete(self, request: AgentRequest) -> AgentResult:
        last_error: Exception | None = None
        for attempt in range(self.config.max_retries + 1):
            started = perf_counter()
            try:
                response = self.client.chat.completions.create(**self._request_kwargs(request))
                text = _extract_content(response).strip()
                if not text:
                    raise AgentBackendError(
                        "Provider returned empty response",
                        metadata=self._error_metadata("empty_response"),
                    )
                elapsed_ms = int((perf_counter() - started) * 1000)
                return AgentResult(
                    text=f"{text}\n",
                    metadata={
                        "provider": self.config.provider,
                        "model": self.config.model,
                        "status": "PASS",
                        "elapsed_ms": elapsed_ms,
                        "response_id": _get_value(response, "id"),
                        "finish_reason": _extract_finish_reason(response),
                        "usage": _usage_to_dict(_get_value(response, "usage")),
                    },
                )
            except Exception as exc:
                last_error = exc
                if attempt >= self.config.max_retries:
                    metadata = self._error_metadata(type(exc).__name__)
                    if isinstance(exc, AgentBackendError):
                        metadata.update(exc.metadata)
                    raise AgentBackendError(str(exc), metadata=metadata) from exc
        raise AgentBackendError(str(last_error), metadata=self._error_metadata("unknown"))

    def _request_kwargs(self, request: AgentRequest) -> dict[str, Any]:
        kwargs: dict[str, Any] = {
            "model": self.config.model,
            "messages": _messages_for_request(request),
        }
        if self.config.temperature is not None:
            kwargs["temperature"] = self.config.temperature
        if self.config.max_completion_tokens is not None:
            kwargs["max_completion_tokens"] = self.config.max_completion_tokens
        if self.config.thinking is not None:
            kwargs["extra_body"] = {"thinking": {"type": self.config.thinking}}
        return kwargs

    def _error_metadata(self, error_type: str) -> dict[str, object]:
        return {
            "provider": self.config.provider,
            "model": self.config.model,
            "status": "FAIL",
            "error_type": error_type,
        }

    @staticmethod
    def _build_client(config: ResolvedLLMConfig) -> Any:
        from openai import OpenAI

        return OpenAI(
            api_key=config.api_key,
            base_url=config.base_url,
            timeout=config.timeout_seconds,
        )


def _messages_for_request(request: AgentRequest) -> list[dict[str, str]]:
    metadata_lines = "\n".join(
        f"- {key}: {value}" for key, value in sorted(request.metadata.items())
    )
    return [
        {
            "role": "system",
            "content": (
                "你是长篇小说压缩改写流水线中的写作 Agent。"
                "只输出当前章节正文，不输出分析、标题解释、Markdown 代码块或字数报告。"
            ),
        },
        {
            "role": "user",
            "content": (
                f"agent_name: {request.agent_name}\n"
                f"task: {request.task}\n"
                f"chapter_number: {request.chapter}\n"
                f"metadata:\n{metadata_lines}\n"
                "请按 target_chars 附近生成，且必须保持在 chapter_min_chars 到 chapter_max_chars 范围内。"
            ),
        },
    ]


def _extract_content(response: Any) -> str:
    choices = _get_value(response, "choices") or []
    first = choices[0]
    message = _get_value(first, "message")
    return str(_get_value(message, "content") or "")


def _extract_finish_reason(response: Any) -> object:
    choices = _get_value(response, "choices") or []
    if not choices:
        return None
    return _get_value(choices[0], "finish_reason")


def _usage_to_dict(usage: Any) -> dict[str, object]:
    if usage is None:
        return {}
    if isinstance(usage, dict):
        return dict(usage)
    return {
        key: value
        for key in ("prompt_tokens", "completion_tokens", "total_tokens", "cached_tokens")
        if (value := getattr(usage, key, None)) is not None
    }


def _get_value(value: Any, name: str) -> Any:
    if isinstance(value, dict):
        return value.get(name)
    return getattr(value, name, None)
