# Kimi Backend Integration Design

## Context

The merged MVP keeps all generation behind `AgentBackend` and uses `DeterministicAgentBackend` by default. The next increment is to add a real provider backend without changing the stage orchestration contract or making tests depend on network access.

The target provider is Kimi API. The official Kimi documentation states that the API is compatible with OpenAI Chat Completions, uses SDK `base_url="https://api.moonshot.cn/v1"`, authenticates with `Authorization: Bearer $MOONSHOT_API_KEY`, and currently documents the model ID `kimi-k2.6`.

References:

- https://platform.kimi.com/docs/guide/start-using-kimi-api
- https://platform.kimi.com/docs/api/overview
- https://platform.kimi.com/docs/models
- https://platform.kimi.com/docs/api/chat

## Goals

- Keep deterministic execution as the default and preserve the current test suite behavior.
- Add a production-capable Kimi backend using the OpenAI Python SDK and Kimi's OpenAI-compatible API.
- Make provider settings explicit through CLI flags and config fields.
- Never persist API keys or full provider secrets in task artifacts or logs.
- Capture enough call metadata in `logs/agent_calls.jsonl` to debug provider usage.

## Non-Goals

- Do not implement streaming output in this increment.
- Do not add file upload, multimodal inputs, tool calls, or Kimi batch APIs.
- Do not replace quality gates with LLM judges yet.
- Do not make real network tests mandatory in CI.
- Do not migrate from Chat Completions to another API surface.

## Provider Model

Add a backend selector with these values:

- `deterministic`: existing offline backend, default.
- `kimi`: preset for Kimi API.
- `openai-compatible`: generic backend for any Chat Completions compatible provider.

Kimi preset values:

- `provider`: `kimi`
- `base_url`: `https://api.moonshot.cn/v1`
- `api_key_env`: `MOONSHOT_API_KEY`
- `model`: `kimi-k2.6`
- `thinking`: optional, `enabled` or `disabled`; passed as `extra_body={"thinking": {"type": value}}` only when configured.

The user-facing shorthand "kimi2.6" maps to the actual API model ID `kimi-k2.6`.

## CLI Contract

`fiction-codex run` gains optional flags:

```powershell
fiction-codex run `
  --task-dir out/kimi-demo `
  --source source.txt `
  --book-title 演示小说 `
  --backend kimi `
  --llm-model kimi-k2.6 `
  --llm-thinking disabled `
  --max-completion-tokens 2048
```

Generic compatible provider example:

```powershell
fiction-codex run `
  --task-dir out/provider-demo `
  --source source.txt `
  --book-title 演示小说 `
  --backend openai-compatible `
  --llm-base-url https://api.example.com/v1 `
  --llm-api-key-env PROVIDER_API_KEY `
  --llm-model provider-model
```

If `--backend deterministic` is used, LLM flags are accepted but ignored unless they conflict with validation in `TaskConfig`.

## Configuration

Extend `TaskConfig` with LLM fields:

- `backend: Literal["deterministic", "kimi", "openai-compatible"] = "deterministic"`
- `llm_model: str | None = None`
- `llm_base_url: str | None = None`
- `llm_api_key_env: str | None = None`
- `llm_temperature: float | None = None`
- `max_completion_tokens: int | None = None`
- `llm_timeout_seconds: float = 60.0`
- `llm_max_retries: int = 2`
- `llm_thinking: Literal["enabled", "disabled"] | None = None`

Validation:

- `kimi` resolves missing `llm_model`, `llm_base_url`, and `llm_api_key_env` to the preset values.
- `openai-compatible` requires `llm_model`, `llm_base_url`, and `llm_api_key_env`.
- `llm_thinking` is valid only for `kimi` in this increment.
- API key values are never stored in config, only the environment variable name.

## Backend Architecture

Keep the existing `AgentBackend` protocol unchanged:

```python
class AgentBackend(Protocol):
    def complete(self, request: AgentRequest) -> AgentResult:
        ...
```

Add:

- `src/fiction_codex/llm_config.py`: provider resolution and API key lookup.
- `src/fiction_codex/backends/openai_compatible.py`: OpenAI-compatible implementation.
- `src/fiction_codex/backends/__init__.py`: exports backend factory helpers.

`OpenAICompatibleAgentBackend` accepts a resolved provider config and an optional client object. The optional client keeps unit tests offline and makes SDK calls mockable.

## Prompt Mapping

The MVP writer currently passes `AgentRequest` with a task name, chapter number, book title, and chapter title. The real backend maps this to a conservative two-message Chat Completions request:

- `system`: identifies the role as a long-fiction rewrite pipeline writer and requires direct chapter prose output only.
- `user`: includes `agent_name`, `task`, `chapter_number`, `book_title`, `chapter_title`, and the serialized metadata.

The backend returns `AgentResult(text=assistant_content, score=metadata_score, metadata={...})`. Metadata includes provider, model, response ID, finish reason, token usage if provided, and elapsed milliseconds.

## Error Handling

Missing key:

- Fail before making a network request.
- Raise `RuntimeError` with the missing environment variable name.
- Do not print or persist secret values.

Provider errors:

- Retry up to `llm_max_retries` for transient SDK exceptions.
- Preserve the final error message in pipeline failure state and event log.
- Store a failed agent call log entry with provider/model/status/error_type, without request content if the call failed before completion.

Empty response:

- Treat as a provider failure and retry.
- After retries are exhausted, raise `RuntimeError`.

## Audit Logging

Continue writing `logs/agent_calls.jsonl`, adding these fields when available:

- `provider`
- `model`
- `status`: `PASS` or `FAIL`
- `elapsed_ms`
- `response_id`
- `finish_reason`
- `usage`
- `error_type`

The log must not include API key values.

## Testing

Offline tests:

- Kimi preset resolves to `base_url=https://api.moonshot.cn/v1`, `api_key_env=MOONSHOT_API_KEY`, and `model=kimi-k2.6`.
- Generic provider requires `base_url`, `api_key_env`, and `model`.
- Missing API key raises a clear error.
- Fake OpenAI client receives model, messages, `max_completion_tokens`, and Kimi `thinking` in `extra_body`.
- Backend returns assistant content and usage metadata.
- CLI passes provider flags into `TaskConfig`.
- Deterministic backend remains default and existing full pipeline tests still pass.

Optional manual smoke:

```powershell
$env:MOONSHOT_API_KEY = "<redacted>"
fiction-codex run --task-dir out/kimi-smoke --source source.txt --book-title 演示小说 --backend kimi --llm-thinking disabled --max-completion-tokens 2048
```

Manual smoke is not part of automated verification because it consumes external API credits and depends on credentials.

## Documentation

Update `README.md` with:

- deterministic default run
- Kimi API setup using `MOONSHOT_API_KEY`
- Kimi run command using `--backend kimi`
- warning that real provider calls cost money and may produce non-deterministic output
- exact model ID `kimi-k2.6`

## Acceptance Criteria

- `fiction-codex run` still works with no provider flags.
- `fiction-codex run --backend kimi` uses the Kimi preset and fails clearly if `MOONSHOT_API_KEY` is missing.
- `fiction-codex run --backend openai-compatible` validates required provider flags.
- Unit tests use fake clients and perform no network calls.
- `pytest -q` and `ruff check .` pass.
- No API key is written to `config.json`, `pipeline_state.json`, `events.jsonl`, or `agent_calls.jsonl`.
