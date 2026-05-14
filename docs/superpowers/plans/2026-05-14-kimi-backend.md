# Kimi Backend Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a Kimi/OpenAI-compatible real LLM backend while enforcing 60 chapters, 1,100-2,500 characters per chapter, and 70,000-150,000 final characters.

**Architecture:** Preserve the existing `AgentBackend` protocol and deterministic default. Add provider resolution, an OpenAI-compatible backend with a Kimi preset, word-budget allocation before and during Stage 2, and size validation in quality/final gates.

**Tech Stack:** Python 3.12, Pydantic v2, Typer, OpenAI Python SDK, pytest, ruff.

---

## File Structure

- Modify `pyproject.toml`: add `openai>=1.0`.
- Modify `src/fiction_codex/models/pipeline.py`: add backend and LLM/size config fields with validation.
- Create `src/fiction_codex/llm_config.py`: resolve deterministic, Kimi, and generic provider settings without persisting secrets.
- Create `src/fiction_codex/backends/__init__.py`: backend factory.
- Create `src/fiction_codex/backends/openai_compatible.py`: OpenAI-compatible Chat Completions backend.
- Modify `src/fiction_codex/workers/audit.py`: log provider call metadata and failed calls without secrets.
- Modify `src/fiction_codex/workers/writer.py`: add target size metadata to `AgentRequest`, log failed calls, keep `actual_chars` current.
- Create `src/fiction_codex/workers/word_budget.py`: initial per-chapter targets and post-batch rebalancing.
- Modify `src/fiction_codex/workers/stage1_assets.py`: write initial `target_chars` to chapter state.
- Modify `src/fiction_codex/workers/quality_gate.py`: fail short chapters and warn overlong chapters.
- Modify `src/fiction_codex/workers/reviser.py`: trim overlong chapters and update state after revision.
- Modify `src/fiction_codex/workers/assembly.py`: fail final assembly outside 70,000-150,000 characters.
- Modify `src/fiction_codex/orchestrator.py`: select backend from config and rebalance word budgets after each batch.
- Modify `src/fiction_codex/cli.py`: add provider and size flags.
- Modify `README.md`: document deterministic and Kimi usage.
- Add/modify tests under `tests/models`, `tests/workers`, `tests/backends`, and `tests/integration`.

---

### Task 1: Config Model and Dependency

**Files:**
- Modify: `pyproject.toml`
- Modify: `src/fiction_codex/models/pipeline.py`
- Test: `tests/models/test_pipeline_models.py`

- [ ] **Step 1: Write failing config tests**

Append these tests to `tests/models/test_pipeline_models.py`:

```python
def test_task_config_defaults_include_kimi_ready_size_limits() -> None:
    config = TaskConfig(task_dir="out/demo", source_txt="source.txt", book_title="演示小说")

    assert config.backend == "deterministic"
    assert config.llm_model is None
    assert config.llm_base_url is None
    assert config.llm_api_key_env is None
    assert config.llm_temperature is None
    assert config.max_completion_tokens is None
    assert config.llm_timeout_seconds == 60.0
    assert config.llm_max_retries == 2
    assert config.llm_thinking is None
    assert config.chapter_min_chars == 1100
    assert config.chapter_max_chars == 2500
    assert config.target_total_chars is None


def test_openai_compatible_requires_provider_fields() -> None:
    with pytest.raises(ValidationError):
        TaskConfig(
            task_dir="out/demo",
            source_txt="source.txt",
            book_title="演示小说",
            backend="openai-compatible",
            llm_model="provider-model",
        )


def test_kimi_accepts_thinking_and_generic_backend_rejects_it() -> None:
    kimi = TaskConfig(
        task_dir="out/demo",
        source_txt="source.txt",
        book_title="演示小说",
        backend="kimi",
        llm_thinking="disabled",
    )
    assert kimi.llm_thinking == "disabled"

    with pytest.raises(ValidationError):
        TaskConfig(
            task_dir="out/demo",
            source_txt="source.txt",
            book_title="演示小说",
            backend="openai-compatible",
            llm_base_url="https://api.example.com/v1",
            llm_api_key_env="PROVIDER_API_KEY",
            llm_model="provider-model",
            llm_thinking="disabled",
        )


def test_task_config_rejects_impossible_word_budget() -> None:
    with pytest.raises(ValidationError):
        TaskConfig(
            task_dir="out/demo",
            source_txt="source.txt",
            book_title="演示小说",
            chapter_target=60,
            target_min_chars=70_000,
            target_max_chars=150_000,
            chapter_min_chars=100,
            chapter_max_chars=1000,
        )
```

- [ ] **Step 2: Run config tests to verify RED**

Run:

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'
python -m pytest tests/models/test_pipeline_models.py -q
```

Expected: failures mentioning missing `backend`, `chapter_min_chars`, or validation fields.

- [ ] **Step 3: Implement config fields**

In `src/fiction_codex/models/pipeline.py`, import `Literal` and `model_validator`, then extend `TaskConfig`:

```python
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator
```

Add fields after `manual_review_frequency`:

```python
    backend: Literal["deterministic", "kimi", "openai-compatible"] = "deterministic"
    llm_model: str | None = None
    llm_base_url: str | None = None
    llm_api_key_env: str | None = None
    llm_temperature: float | None = Field(default=None, ge=0, le=2)
    max_completion_tokens: int | None = Field(default=None, ge=1)
    llm_timeout_seconds: float = Field(default=60.0, gt=0)
    llm_max_retries: int = Field(default=2, ge=0)
    llm_thinking: Literal["enabled", "disabled"] | None = None
    chapter_min_chars: int = Field(default=1100, ge=1)
    chapter_max_chars: int = Field(default=2500, ge=1)
    target_total_chars: int | None = Field(default=None, ge=1)
```

Add this validator inside `TaskConfig`:

```python
    @model_validator(mode="after")
    def validate_provider_and_word_budget(self) -> "TaskConfig":
        if self.target_min_chars > self.target_max_chars:
            raise ValueError("target_min_chars must be <= target_max_chars")
        if self.chapter_min_chars > self.chapter_max_chars:
            raise ValueError("chapter_min_chars must be <= chapter_max_chars")
        if self.chapter_max_chars * self.chapter_target < self.target_min_chars:
            raise ValueError("chapter_max_chars cannot reach target_min_chars")
        if self.chapter_min_chars * self.chapter_target > self.target_max_chars:
            raise ValueError("chapter_min_chars exceeds target_max_chars")
        if self.target_total_chars is not None and not (
            self.target_min_chars <= self.target_total_chars <= self.target_max_chars
        ):
            raise ValueError("target_total_chars must be inside target range")
        if self.backend == "openai-compatible":
            missing = [
                name
                for name, value in (
                    ("llm_model", self.llm_model),
                    ("llm_base_url", self.llm_base_url),
                    ("llm_api_key_env", self.llm_api_key_env),
                )
                if not value
            ]
            if missing:
                raise ValueError(
                    "openai-compatible backend requires " + ", ".join(missing)
                )
        if self.llm_thinking is not None and self.backend != "kimi":
            raise ValueError("llm_thinking is only supported for kimi backend")
        return self
```

- [ ] **Step 4: Add OpenAI SDK dependency**

Add `"openai>=1.0",` to the `[project].dependencies` list in `pyproject.toml`.

- [ ] **Step 5: Run config tests to verify GREEN**

Run:

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'
python -m pytest tests/models/test_pipeline_models.py -q
```

Expected: all tests in the file pass.

- [ ] **Step 6: Commit**

```powershell
git add pyproject.toml src/fiction_codex/models/pipeline.py tests/models/test_pipeline_models.py
git commit -m "feat: add llm and word budget config"
```

---

### Task 2: Provider Resolution and OpenAI-Compatible Backend

**Files:**
- Create: `src/fiction_codex/llm_config.py`
- Create: `src/fiction_codex/backends/__init__.py`
- Create: `src/fiction_codex/backends/openai_compatible.py`
- Modify: `src/fiction_codex/workers/audit.py`
- Test: `tests/backends/test_llm_config.py`
- Test: `tests/backends/test_openai_compatible_backend.py`

- [ ] **Step 1: Write failing provider config tests**

Create `tests/backends/test_llm_config.py`:

```python
import pytest

from fiction_codex.llm_config import resolve_llm_config
from fiction_codex.models.pipeline import TaskConfig


def test_resolve_kimi_preset_reads_moonshot_key() -> None:
    config = TaskConfig(
        task_dir="out/demo",
        source_txt="source.txt",
        book_title="演示小说",
        backend="kimi",
        llm_thinking="disabled",
    )

    resolved = resolve_llm_config(config, environ={"MOONSHOT_API_KEY": "secret"})

    assert resolved.provider == "kimi"
    assert resolved.model == "kimi-k2.6"
    assert resolved.base_url == "https://api.moonshot.cn/v1"
    assert resolved.api_key == "secret"
    assert resolved.api_key_env == "MOONSHOT_API_KEY"
    assert resolved.thinking == "disabled"


def test_resolve_kimi_missing_key_names_env_var() -> None:
    config = TaskConfig(
        task_dir="out/demo",
        source_txt="source.txt",
        book_title="演示小说",
        backend="kimi",
    )

    with pytest.raises(RuntimeError, match="MOONSHOT_API_KEY"):
        resolve_llm_config(config, environ={})


def test_resolve_openai_compatible_uses_explicit_fields() -> None:
    config = TaskConfig(
        task_dir="out/demo",
        source_txt="source.txt",
        book_title="演示小说",
        backend="openai-compatible",
        llm_base_url="https://api.example.com/v1",
        llm_api_key_env="PROVIDER_API_KEY",
        llm_model="provider-model",
        max_completion_tokens=2048,
    )

    resolved = resolve_llm_config(config, environ={"PROVIDER_API_KEY": "provider-secret"})

    assert resolved.provider == "openai-compatible"
    assert resolved.model == "provider-model"
    assert resolved.base_url == "https://api.example.com/v1"
    assert resolved.api_key == "provider-secret"
    assert resolved.max_completion_tokens == 2048
```

- [ ] **Step 2: Write failing backend tests**

Create `tests/backends/test_openai_compatible_backend.py`:

```python
from types import SimpleNamespace

import pytest

from fiction_codex.agents import AgentRequest
from fiction_codex.backends.openai_compatible import OpenAICompatibleAgentBackend
from fiction_codex.llm_config import ResolvedLLMConfig


class FakeCompletions:
    def __init__(self) -> None:
        self.calls = []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        return SimpleNamespace(
            id="cmpl_test",
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(content="章节正文"),
                    finish_reason="stop",
                )
            ],
            usage=SimpleNamespace(
                prompt_tokens=10,
                completion_tokens=20,
                total_tokens=30,
            ),
        )


class FakeChat:
    def __init__(self) -> None:
        self.completions = FakeCompletions()


class FakeClient:
    def __init__(self) -> None:
        self.chat = FakeChat()


def _config() -> ResolvedLLMConfig:
    return ResolvedLLMConfig(
        provider="kimi",
        model="kimi-k2.6",
        base_url="https://api.moonshot.cn/v1",
        api_key_env="MOONSHOT_API_KEY",
        api_key="secret",
        temperature=None,
        max_completion_tokens=4096,
        timeout_seconds=60.0,
        max_retries=2,
        thinking="disabled",
    )


def test_backend_sends_chat_completion_with_kimi_thinking() -> None:
    client = FakeClient()
    backend = OpenAICompatibleAgentBackend(config=_config(), client=client)

    result = backend.complete(
        AgentRequest(
            agent_name="writer",
            task="draft_chapter",
            chapter=1,
            metadata={
                "book_title": "演示小说",
                "chapter_title": "第一章",
                "target_chars": 1500,
                "chapter_min_chars": 1100,
                "chapter_max_chars": 2500,
            },
        )
    )

    call = client.chat.completions.calls[0]
    assert call["model"] == "kimi-k2.6"
    assert call["max_completion_tokens"] == 4096
    assert call["extra_body"] == {"thinking": {"type": "disabled"}}
    assert call["messages"][0]["role"] == "system"
    assert call["messages"][1]["role"] == "user"
    assert "1500" in call["messages"][1]["content"]
    assert result.text == "章节正文\n"
    assert result.metadata["provider"] == "kimi"
    assert result.metadata["model"] == "kimi-k2.6"
    assert result.metadata["usage"]["total_tokens"] == 30


def test_backend_retries_empty_response_then_fails() -> None:
    class EmptyCompletions:
        def __init__(self) -> None:
            self.calls = 0

        def create(self, **kwargs):
            self.calls += 1
            return SimpleNamespace(
                id="empty",
                choices=[SimpleNamespace(message=SimpleNamespace(content=""), finish_reason="stop")],
                usage={},
            )

    class EmptyClient:
        def __init__(self) -> None:
            self.chat = SimpleNamespace(completions=EmptyCompletions())

    client = EmptyClient()
    config = _config().model_copy(update={"max_retries": 1})
    backend = OpenAICompatibleAgentBackend(config=config, client=client)

    with pytest.raises(RuntimeError, match="empty response"):
        backend.complete(AgentRequest(agent_name="writer", task="draft_chapter"))
    assert client.chat.completions.calls == 2
```

- [ ] **Step 3: Run backend tests to verify RED**

Run:

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'
python -m pytest tests/backends/test_llm_config.py tests/backends/test_openai_compatible_backend.py -q
```

Expected: import failures for missing `fiction_codex.llm_config` and backend package.

- [ ] **Step 4: Implement `llm_config.py`**

Create `src/fiction_codex/llm_config.py`:

```python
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
```

- [ ] **Step 5: Implement OpenAI-compatible backend**

Create `src/fiction_codex/backends/openai_compatible.py` with:

```python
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
    metadata_lines = "\n".join(f"- {key}: {value}" for key, value in sorted(request.metadata.items()))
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
```

- [ ] **Step 6: Implement backend factory**

Create `src/fiction_codex/backends/__init__.py`:

```python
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
```

- [ ] **Step 7: Extend audit for provider metadata and failures**

In `src/fiction_codex/workers/audit.py`, update `append_agent_call` payload to include selected metadata keys from `result.metadata`. Add:

```python
def append_agent_failure(
    task_paths: TaskPaths,
    *,
    request: AgentRequest,
    error: Exception,
) -> None:
    metadata = getattr(error, "metadata", {})
    _append_jsonl(
        task_paths.logs_dir / "agent_calls.jsonl",
        {
            "timestamp": _timestamp(),
            "agent_name": request.agent_name,
            "task": request.task,
            "chapter": request.chapter,
            "status": "FAIL",
            "error_type": type(error).__name__,
            "error_message": str(error),
            **_safe_provider_metadata(metadata),
        },
    )
```

Add a helper:

```python
def _safe_provider_metadata(metadata: dict[str, Any]) -> dict[str, Any]:
    allowed = {
        "provider",
        "model",
        "status",
        "elapsed_ms",
        "response_id",
        "finish_reason",
        "usage",
        "error_type",
    }
    return {key: metadata[key] for key in allowed if key in metadata}
```

- [ ] **Step 8: Run backend tests to verify GREEN**

Run:

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'
python -m pytest tests/backends/test_llm_config.py tests/backends/test_openai_compatible_backend.py -q
```

Expected: all backend tests pass.

- [ ] **Step 9: Commit**

```powershell
git add src/fiction_codex/llm_config.py src/fiction_codex/backends tests/backends src/fiction_codex/workers/audit.py
git commit -m "feat: add openai compatible agent backend"
```

---

### Task 3: CLI and Orchestrator Wiring

**Files:**
- Modify: `src/fiction_codex/cli.py`
- Modify: `src/fiction_codex/orchestrator.py`
- Modify: `src/fiction_codex/workers/writer.py`
- Test: `tests/integration/test_pipeline_happy_path.py`
- Test: `tests/workers/test_writer.py`

- [ ] **Step 1: Write failing CLI tests**

Append to `tests/integration/test_pipeline_happy_path.py`:

```python
def test_cli_run_with_kimi_missing_key_fails_before_output(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.delenv("MOONSHOT_API_KEY", raising=False)
    runner = CliRunner()
    source = tmp_path / "source.txt"
    task_dir = tmp_path / "task"
    source.write_text("第一章 起风了\n正文", encoding="utf-8")

    result = runner.invoke(
        app,
        [
            "run",
            "--task-dir",
            str(task_dir),
            "--source",
            str(source),
            "--book-title",
            "演示小说",
            "--backend",
            "kimi",
            "--llm-thinking",
            "disabled",
        ],
    )

    assert result.exit_code != 0
    assert "MOONSHOT_API_KEY" in result.output


def test_cli_run_help_lists_llm_and_size_flags() -> None:
    runner = CliRunner()
    result = runner.invoke(app, ["run", "--help"])

    assert result.exit_code == 0
    assert "--backend" in result.output
    assert "--llm-model" in result.output
    assert "--chapter-min-chars" in result.output
    assert "--chapter-max-chars" in result.output
```

- [ ] **Step 2: Write failing writer metadata test**

Append to `tests/workers/test_writer.py`:

```python
class CapturingBackend:
    def __init__(self) -> None:
        self.requests = []

    def complete(self, request):
        self.requests.append(request)
        return AgentResult(text="正文" * 600)


def test_write_batch_passes_target_chars_to_backend(tmp_path: Path) -> None:
    paths = TaskPaths.from_root(tmp_path / "task")
    paths.ensure_dirs()
    config = TaskConfig(task_dir=str(paths.root), source_txt="source.txt", book_title="演示小说")
    backend = CapturingBackend()
    write_json(
        paths.completed_chapters_path,
        {
            "chapters": [
                {
                    "chapter_number": 1,
                    "title": "第一章",
                    "status": ChapterStatus.PLANNED.value,
                    "target_chars": 1500,
                    "deps": [],
                }
            ]
        },
    )

    write_batch(config=config, task_paths=paths, chapter_numbers=[1], backend=backend)

    metadata = backend.requests[0].metadata
    assert metadata["target_chars"] == 1500
    assert metadata["chapter_min_chars"] == 1100
    assert metadata["chapter_max_chars"] == 2500
```

Add imports if missing:

```python
from fiction_codex.agents import AgentResult
```

- [ ] **Step 3: Run CLI/writer tests to verify RED**

Run:

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'
python -m pytest tests/integration/test_pipeline_happy_path.py tests/workers/test_writer.py -q
```

Expected: failures for missing CLI options and missing metadata.

- [ ] **Step 4: Wire CLI to `TaskConfig` and backend factory**

In `src/fiction_codex/cli.py`, import `run_configured_pipeline`. Expand `run` options:

```python
    backend: str = typer.Option("deterministic", "--backend"),
    llm_model: str | None = typer.Option(None, "--llm-model"),
    llm_base_url: str | None = typer.Option(None, "--llm-base-url"),
    llm_api_key_env: str | None = typer.Option(None, "--llm-api-key-env"),
    llm_temperature: float | None = typer.Option(None, "--llm-temperature"),
    max_completion_tokens: int | None = typer.Option(None, "--max-completion-tokens"),
    llm_timeout_seconds: float = typer.Option(60.0, "--llm-timeout-seconds"),
    llm_max_retries: int = typer.Option(2, "--llm-max-retries"),
    llm_thinking: str | None = typer.Option(None, "--llm-thinking"),
    chapter_min_chars: int = typer.Option(1100, "--chapter-min-chars"),
    chapter_max_chars: int = typer.Option(2500, "--chapter-max-chars"),
    target_total_chars: int | None = typer.Option(None, "--target-total-chars"),
```

Build `TaskConfig` in the command and call `run_configured_pipeline(config=config)`. Catch `RuntimeError` and raise `typer.BadParameter(str(exc))` only for setup errors from provider resolution.

- [ ] **Step 5: Wire orchestrator backend factory**

In `src/fiction_codex/orchestrator.py`, import:

```python
from fiction_codex.backends import create_agent_backend
```

Change:

```python
active_backend = backend or DeterministicAgentBackend()
```

to:

```python
active_backend = backend or create_agent_backend(config)
```

Keep `run_pipeline(...)` deterministic by constructing default `TaskConfig` with no backend fields.

- [ ] **Step 6: Add target metadata and failed call logging in writer**

In `src/fiction_codex/workers/writer.py`, import `append_agent_failure`. Add target size metadata:

```python
                "target_chars": record.get("target_chars"),
                "chapter_min_chars": config.chapter_min_chars,
                "chapter_max_chars": config.chapter_max_chars,
```

Wrap backend call:

```python
        try:
            result = backend.complete(request)
        except Exception as exc:
            append_agent_failure(task_paths=task_paths, request=request, error=exc)
            raise
```

- [ ] **Step 7: Run CLI/writer tests to verify GREEN**

Run:

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'
python -m pytest tests/integration/test_pipeline_happy_path.py tests/workers/test_writer.py -q
```

Expected: all selected tests pass.

- [ ] **Step 8: Commit**

```powershell
git add src/fiction_codex/cli.py src/fiction_codex/orchestrator.py src/fiction_codex/workers/writer.py tests/integration/test_pipeline_happy_path.py tests/workers/test_writer.py
git commit -m "feat: wire llm backend into cli pipeline"
```

---

### Task 4: Word Budget Allocation and Rebalancing

**Files:**
- Create: `src/fiction_codex/workers/word_budget.py`
- Modify: `src/fiction_codex/workers/stage1_assets.py`
- Modify: `src/fiction_codex/orchestrator.py`
- Test: `tests/workers/test_word_budget.py`
- Test: `tests/workers/test_stage1_assets.py`

- [ ] **Step 1: Write failing word budget tests**

Create `tests/workers/test_word_budget.py`:

```python
from pathlib import Path

import pytest

from fiction_codex.io.files import read_json, write_json
from fiction_codex.models.pipeline import ChapterStatus, TaskConfig
from fiction_codex.paths import TaskPaths
from fiction_codex.workers.word_budget import (
    allocate_chapter_targets,
    rebalance_remaining_targets,
    resolved_target_total_chars,
)


def _config(tmp_path: Path, *, chapter_target: int = 60) -> TaskConfig:
    return TaskConfig(
        task_dir=str(tmp_path / "task"),
        source_txt="source.txt",
        book_title="演示小说",
        chapter_target=chapter_target,
    )


def test_allocate_chapter_targets_keeps_all_chapters_inside_bounds(tmp_path: Path) -> None:
    config = _config(tmp_path)

    targets = allocate_chapter_targets(config)

    assert len(targets) == 60
    assert min(targets.values()) >= 1100
    assert max(targets.values()) <= 2500
    assert 70_000 <= sum(targets.values()) <= 150_000
    assert sum(targets.values()) == resolved_target_total_chars(config)


def test_rebalance_remaining_targets_compensates_for_short_actuals(tmp_path: Path) -> None:
    paths = TaskPaths.from_root(tmp_path / "task")
    paths.ensure_dirs()
    config = _config(tmp_path, chapter_target=4)
    write_json(
        paths.completed_chapters_path,
        {
            "chapters": [
                {"chapter_number": 1, "status": ChapterStatus.ARCHIVED.value, "target_chars": 1500, "actual_chars": 1100},
                {"chapter_number": 2, "status": ChapterStatus.ARCHIVED.value, "target_chars": 1500, "actual_chars": 1100},
                {"chapter_number": 3, "status": ChapterStatus.PLANNED.value, "target_chars": 1500},
                {"chapter_number": 4, "status": ChapterStatus.PLANNED.value, "target_chars": 1500},
            ]
        },
    )

    result = rebalance_remaining_targets(config=config, task_paths=paths)

    assert result.possible is True
    state = read_json(paths.completed_chapters_path)
    remaining = [chapter for chapter in state["chapters"] if chapter["chapter_number"] in (3, 4)]
    assert [chapter["target_chars"] for chapter in remaining] == [1900, 1900]


def test_rebalance_reports_impossible_budget(tmp_path: Path) -> None:
    paths = TaskPaths.from_root(tmp_path / "task")
    paths.ensure_dirs()
    config = TaskConfig(
        task_dir=str(paths.root),
        source_txt="source.txt",
        book_title="演示小说",
        chapter_target=2,
        target_min_chars=3000,
        target_max_chars=5000,
        chapter_min_chars=1100,
        chapter_max_chars=2500,
        target_total_chars=5000,
    )
    write_json(
        paths.completed_chapters_path,
        {
            "chapters": [
                {"chapter_number": 1, "status": ChapterStatus.ARCHIVED.value, "target_chars": 2500, "actual_chars": 100},
                {"chapter_number": 2, "status": ChapterStatus.PLANNED.value, "target_chars": 2500},
            ]
        },
    )

    result = rebalance_remaining_targets(config=config, task_paths=paths)

    assert result.possible is False
    assert "cannot reach target" in result.reason
```

- [ ] **Step 2: Add failing Stage 1 target test**

Append to `tests/workers/test_stage1_assets.py`:

```python
def test_stage1_writes_target_chars_for_every_chapter(tmp_path: Path) -> None:
    source = tmp_path / "source.txt"
    source.write_text("第一章 起风了\n正文", encoding="utf-8")
    paths = TaskPaths.from_root(tmp_path / "task")
    config = TaskConfig(task_dir=str(paths.root), source_txt=str(source), book_title="演示小说")

    build_stage1_assets(config=config, task_paths=paths)

    state = read_json(paths.completed_chapters_path)
    targets = [chapter["target_chars"] for chapter in state["chapters"]]
    assert len(targets) == 60
    assert min(targets) >= 1100
    assert max(targets) <= 2500
    assert 70_000 <= sum(targets) <= 150_000
```

- [ ] **Step 3: Run word budget tests to verify RED**

Run:

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'
python -m pytest tests/workers/test_word_budget.py tests/workers/test_stage1_assets.py -q
```

Expected: import failure for missing `word_budget` and missing `target_chars`.

- [ ] **Step 4: Implement `word_budget.py`**

Create `src/fiction_codex/workers/word_budget.py`:

```python
from dataclasses import dataclass
from math import ceil

from fiction_codex.io.files import read_json, write_json
from fiction_codex.models.pipeline import ChapterStatus, TaskConfig
from fiction_codex.paths import TaskPaths


@dataclass(frozen=True)
class WordBudgetResult:
    possible: bool
    reason: str = ""


def resolved_target_total_chars(config: TaskConfig) -> int:
    if config.target_total_chars is not None:
        return config.target_total_chars
    default = config.chapter_target * 1500
    return min(max(default, config.target_min_chars), config.target_max_chars)


def allocate_chapter_targets(config: TaskConfig) -> dict[int, int]:
    total = resolved_target_total_chars(config)
    base = total // config.chapter_target
    remainder = total % config.chapter_target
    targets: dict[int, int] = {}
    for chapter_number in range(1, config.chapter_target + 1):
        target = base + (1 if chapter_number <= remainder else 0)
        targets[chapter_number] = _clamp(target, config.chapter_min_chars, config.chapter_max_chars)
    delta = total - sum(targets.values())
    _distribute_delta(targets, delta, config.chapter_min_chars, config.chapter_max_chars)
    return targets


def rebalance_remaining_targets(*, config: TaskConfig, task_paths: TaskPaths) -> WordBudgetResult:
    state = read_json(task_paths.completed_chapters_path)
    chapters = state.get("chapters", [])
    completed = [
        chapter
        for chapter in chapters
        if chapter.get("status") in {ChapterStatus.ARCHIVED.value, ChapterStatus.NEEDS_HUMAN_REVIEW.value}
    ]
    remaining = [
        chapter
        for chapter in chapters
        if chapter.get("status") not in {ChapterStatus.ARCHIVED.value, ChapterStatus.NEEDS_HUMAN_REVIEW.value}
    ]
    completed_chars = sum(int(chapter.get("actual_chars") or 0) for chapter in completed)
    target_remaining = resolved_target_total_chars(config) - completed_chars
    min_possible = len(remaining) * config.chapter_min_chars
    max_possible = len(remaining) * config.chapter_max_chars
    if target_remaining < min_possible:
        return WordBudgetResult(False, "remaining chapters cannot reduce enough to reach target")
    if target_remaining > max_possible:
        return WordBudgetResult(False, "remaining chapters cannot reach target")
    if not remaining:
        return WordBudgetResult(True)

    base = target_remaining // len(remaining)
    remainder = target_remaining % len(remaining)
    for index, chapter in enumerate(remaining):
        chapter["target_chars"] = _clamp(
            base + (1 if index < remainder else 0),
            config.chapter_min_chars,
            config.chapter_max_chars,
        )
    delta = target_remaining - sum(int(chapter["target_chars"]) for chapter in remaining)
    _distribute_record_delta(remaining, delta, config.chapter_min_chars, config.chapter_max_chars)
    write_json(task_paths.completed_chapters_path, state)
    return WordBudgetResult(True)


def _clamp(value: int, lower: int, upper: int) -> int:
    return max(lower, min(upper, value))


def _distribute_delta(targets: dict[int, int], delta: int, lower: int, upper: int) -> None:
    direction = 1 if delta > 0 else -1
    remaining = abs(delta)
    while remaining:
        changed = False
        for chapter_number in targets:
            candidate = targets[chapter_number] + direction
            if lower <= candidate <= upper:
                targets[chapter_number] = candidate
                remaining -= 1
                changed = True
                if remaining == 0:
                    return
        if not changed:
            return


def _distribute_record_delta(records: list[dict], delta: int, lower: int, upper: int) -> None:
    direction = 1 if delta > 0 else -1
    remaining = abs(delta)
    while remaining:
        changed = False
        for record in records:
            candidate = int(record["target_chars"]) + direction
            if lower <= candidate <= upper:
                record["target_chars"] = candidate
                remaining -= 1
                changed = True
                if remaining == 0:
                    return
        if not changed:
            return
```

- [ ] **Step 5: Integrate word targets into Stage 1**

In `src/fiction_codex/workers/stage1_assets.py`, import `allocate_chapter_targets`, update `_planned_chapters` to accept `config`, and include `target_chars`:

```python
def _planned_chapters(config: TaskConfig) -> list[dict[str, object]]:
    targets = allocate_chapter_targets(config)
    return [
        {
            "chapter_number": chapter_number,
            "title": "",
            "status": ChapterStatus.PLANNED.value,
            "deps": [] if chapter_number == 1 else [chapter_number - 1],
            "target_chars": targets[chapter_number],
        }
        for chapter_number in range(1, config.chapter_target + 1)
    ]
```

Change the call to `_planned_chapters(config)`.

- [ ] **Step 6: Rebalance after each successful batch**

In `src/fiction_codex/orchestrator.py`, import `rebalance_remaining_targets`. After `update_satellites(...)` and before `_set_batch_state(...)`, call it:

```python
    budget_result = rebalance_remaining_targets(config=config, task_paths=task_paths)
    if not budget_result.possible:
        needs_human_review = True
        append_event(
            task_paths,
            event="word-budget-impossible",
            stage=PipelineStage.STAGE_2,
            status=BatchStatus.NEEDS_HUMAN_REVIEW,
            message=budget_result.reason,
            metadata={"batch_id": batch_id},
        )
```

- [ ] **Step 7: Run word budget tests to verify GREEN**

Run:

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'
python -m pytest tests/workers/test_word_budget.py tests/workers/test_stage1_assets.py tests/workers/test_orchestrator.py -q
```

Expected: selected tests pass.

- [ ] **Step 8: Commit**

```powershell
git add src/fiction_codex/workers/word_budget.py src/fiction_codex/workers/stage1_assets.py src/fiction_codex/orchestrator.py tests/workers/test_word_budget.py tests/workers/test_stage1_assets.py
git commit -m "feat: add chapter word budget allocation"
```

---

### Task 5: Size-Aware Quality Gate and Final Assembly

**Files:**
- Modify: `src/fiction_codex/workers/quality_gate.py`
- Modify: `src/fiction_codex/workers/reviser.py`
- Modify: `src/fiction_codex/workers/writer.py`
- Modify: `src/fiction_codex/workers/assembly.py`
- Modify: `src/fiction_codex/agents.py`
- Test: `tests/workers/test_quality_gate.py`
- Test: `tests/workers/test_assembly.py`
- Test: `tests/workers/test_stage2_batch.py`
- Test: `tests/workers/test_writer.py`

- [ ] **Step 1: Write failing size quality tests**

Append to `tests/workers/test_quality_gate.py`:

```python
def test_quality_gate_fails_chapter_below_min_chars(tmp_path: Path) -> None:
    paths = TaskPaths.from_root(tmp_path / "task")
    paths.ensure_dirs()
    paths.chapter_path(1).write_text("短" * 1099, encoding="utf-8")

    report = run_quality_gate(
        task_paths=paths,
        batch_id=1,
        chapter_numbers=[1],
        chapter_min_chars=1100,
        chapter_max_chars=2500,
    )

    assert report.status == ReviewStatus.FAIL
    assert report.issues[0].code == "chapter-too-short"


def test_quality_gate_warns_chapter_above_max_chars(tmp_path: Path) -> None:
    paths = TaskPaths.from_root(tmp_path / "task")
    paths.ensure_dirs()
    paths.chapter_path(1).write_text("长" * 2501, encoding="utf-8")

    report = run_quality_gate(
        task_paths=paths,
        batch_id=1,
        chapter_numbers=[1],
        chapter_min_chars=1100,
        chapter_max_chars=2500,
    )

    assert report.status == ReviewStatus.WARN
    assert report.issues[0].code == "chapter-too-long"
```

Update existing clean chapter tests to use `"正文" * 600` so the clean text is above 1,100 characters.

- [ ] **Step 2: Write failing final assembly range test**

In `tests/workers/test_assembly.py`, update `_complete_project` to write chapter bodies of at least 1,200 characters. Add:

```python
def test_assembly_rejects_final_text_below_target_range(tmp_path: Path) -> None:
    paths = TaskPaths.from_root(tmp_path / "task")
    paths.ensure_dirs()
    config = TaskConfig(task_dir=str(paths.root), source_txt="source.txt", book_title="演示小说")
    _complete_project(paths)
    for chapter in range(1, 61):
        paths.chapter_path(chapter).write_text("短章\n", encoding="utf-8")

    with pytest.raises(RuntimeError, match="Final char count outside target range"):
        assemble_final_text(config=config, task_paths=paths)
```

- [ ] **Step 3: Write failing deterministic length test**

Append to `tests/workers/test_writer.py`:

```python
def test_deterministic_backend_respects_target_chars(tmp_path: Path) -> None:
    paths = TaskPaths.from_root(tmp_path / "task")
    paths.ensure_dirs()
    config = TaskConfig(task_dir=str(paths.root), source_txt="source.txt", book_title="演示小说")
    write_json(
        paths.completed_chapters_path,
        {
            "chapters": [
                {
                    "chapter_number": 1,
                    "title": "第一章",
                    "status": ChapterStatus.PLANNED.value,
                    "target_chars": 1500,
                    "deps": [],
                }
            ]
        },
    )

    write_batch(
        config=config,
        task_paths=paths,
        chapter_numbers=[1],
        backend=DeterministicAgentBackend(),
    )

    assert 1100 <= len(paths.chapter_path(1).read_text(encoding="utf-8")) <= 2500
```

- [ ] **Step 4: Run size tests to verify RED**

Run:

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'
python -m pytest tests/workers/test_quality_gate.py tests/workers/test_assembly.py tests/workers/test_writer.py -q
```

Expected: failures for unsupported quality gate parameters and short deterministic output.

- [ ] **Step 5: Implement quality size checks**

Change `run_quality_gate` signature:

```python
def run_quality_gate(
    task_paths: TaskPaths,
    batch_id: int,
    chapter_numbers: list[int],
    *,
    chapter_min_chars: int = 0,
    chapter_max_chars: int | None = None,
) -> ReviewReport:
```

After reading text:

```python
        text_length = len(text.strip())
        if chapter_min_chars and text_length < chapter_min_chars:
            issues.append(
                ReviewIssue(
                    code="chapter-too-short",
                    message=f"Chapter has {text_length} chars, below minimum {chapter_min_chars}",
                    severity=ReviewStatus.FAIL,
                    chapter=chapter_label,
                    chapter_number=chapter_number,
                )
            )
        if chapter_max_chars is not None and text_length > chapter_max_chars:
            issues.append(
                ReviewIssue(
                    code="chapter-too-long",
                    message=f"Chapter has {text_length} chars, above maximum {chapter_max_chars}",
                    severity=ReviewStatus.WARN,
                    chapter=chapter_label,
                    chapter_number=chapter_number,
                )
            )
```

In `orchestrator.py`, pass config bounds into every `run_quality_gate` call.

- [ ] **Step 6: Trim overlong chapters in reviser**

In `revise_batch`, after `_remove_warn_patterns(text)`, trim if `source_report` includes `chapter-too-long`:

```python
        if any(
            issue.code == "chapter-too-long" and issue.chapter_number == chapter_number
            for issue in source_report.issues
        ):
            revised = revised[:2500].rstrip() + "\n"
```

This uses the PRD hard limit for this increment.

- [ ] **Step 7: Update writer actual chars after revision**

Add helper in `src/fiction_codex/workers/writer.py`:

```python
def refresh_actual_chars(task_paths: TaskPaths, chapter_numbers: Sequence[int]) -> None:
    state = read_json(task_paths.completed_chapters_path)
    records_by_chapter = {record["chapter_number"]: record for record in state.get("chapters", [])}
    for chapter_number in chapter_numbers:
        chapter_path = task_paths.chapter_path(chapter_number)
        if chapter_path.exists() and chapter_number in records_by_chapter:
            records_by_chapter[chapter_number]["actual_chars"] = len(
                chapter_path.read_text(encoding="utf-8")
            )
    write_json(task_paths.completed_chapters_path, state)
```

Call it after `revise_batch(...)` in `orchestrator.py`.

- [ ] **Step 8: Make deterministic backend honor target_chars**

In `DeterministicAgentBackend.complete`, build a base paragraph and repeat it until it reaches `target_chars`, clamped by `chapter_max_chars`:

```python
        target_chars = int(request.metadata.get("target_chars") or 1500)
        max_chars = int(request.metadata.get("chapter_max_chars") or 2500)
        desired = min(target_chars, max_chars)
        while len(text) < desired:
            text = f"{text}\n{text_seed}"
        text = text[:desired].rstrip()
```

Keep the chapter header and title at the start.

- [ ] **Step 9: Block final assembly outside target range**

In `assemble_final_text`, compute `char_count` before writing `novel_final.txt`. If outside range:

```python
    if not config.target_min_chars <= char_count <= config.target_max_chars:
        write_json(... final_validation ...)
        raise RuntimeError(
            f"Final char count outside target range: {char_count}"
        )
```

Write `final_validation.json` before raising so users have diagnostics.

- [ ] **Step 10: Run size tests to verify GREEN**

Run:

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'
python -m pytest tests/workers/test_quality_gate.py tests/workers/test_assembly.py tests/workers/test_writer.py tests/workers/test_stage2_batch.py -q
```

Expected: selected tests pass.

- [ ] **Step 11: Commit**

```powershell
git add src/fiction_codex/workers/quality_gate.py src/fiction_codex/workers/reviser.py src/fiction_codex/workers/writer.py src/fiction_codex/workers/assembly.py src/fiction_codex/agents.py src/fiction_codex/orchestrator.py tests/workers/test_quality_gate.py tests/workers/test_assembly.py tests/workers/test_writer.py tests/workers/test_stage2_batch.py
git commit -m "feat: enforce chapter and final word budgets"
```

---

### Task 6: Documentation and Full Verification

**Files:**
- Modify: `README.md`
- Test: full test suite

- [ ] **Step 1: Update README**

Add sections:

```markdown
## Kimi Backend

The default backend is deterministic and does not require network access.

To use Kimi API, set `MOONSHOT_API_KEY` and run:

```powershell
$env:MOONSHOT_API_KEY = "<your key>"
fiction-codex run --task-dir out/kimi-demo --source source.txt --book-title 演示小说 --backend kimi --llm-model kimi-k2.6 --llm-thinking disabled --max-completion-tokens 4096
```

Kimi uses the OpenAI-compatible endpoint `https://api.moonshot.cn/v1` and the model ID `kimi-k2.6`.

Real provider runs consume API credits and produce non-deterministic prose. API key values are read from environment variables and are not written to task artifacts.

## Size Targets

Default generation targets:

- 60 chapters
- 1,100-2,500 characters per chapter
- 70,000-150,000 characters for `novel_final.txt`

The pipeline writes per-chapter `target_chars`, adjusts remaining chapter budgets after each batch, and blocks final assembly if the manuscript falls outside the final range.
```

- [ ] **Step 2: Run full tests**

Run:

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'
python -m pytest -q
```

Expected: all tests pass.

- [ ] **Step 3: Run ruff**

Run:

```powershell
python -m ruff check .
```

Expected: `All checks passed!`

- [ ] **Step 4: Run deterministic CLI smoke**

Run:

```powershell
$ErrorActionPreference = 'Stop'
$env:PYTHONDONTWRITEBYTECODE = '1'
$sample = Join-Path (Get-Location) 'sample_source.txt'
$out = Join-Path (Get-Location) 'out\demo'
Remove-Item -LiteralPath $out -Recurse -Force -ErrorAction SilentlyContinue
Set-Content -LiteralPath $sample -Value "第一章 起风了`n正文`n第二章 转折`n正文" -Encoding UTF8
try {
  python -m fiction_codex.cli run --task-dir $out --source $sample --book-title 演示小说
  python -m fiction_codex.cli validate --task-dir $out
  python -m fiction_codex.cli assemble --task-dir $out
}
finally {
  Remove-Item -LiteralPath $sample -Force -ErrorAction SilentlyContinue
  Remove-Item -LiteralPath $out -Recurse -Force -ErrorAction SilentlyContinue
}
```

Expected: all commands exit 0.

- [ ] **Step 5: Verify no API keys are persisted**

Run:

```powershell
rg -n "MOONSHOT_API_KEY|secret|PROVIDER_API_KEY" src tests README.md docs
```

Expected: only env var names and fake test secrets appear; no real key values.

- [ ] **Step 6: Commit docs**

```powershell
git add README.md
git commit -m "docs: document kimi backend usage"
```

- [ ] **Step 7: Final status**

Run:

```powershell
git status --short
git log --oneline -5
```

Expected: clean working tree and recent commits for config, backend, CLI wiring, word budget, size gates, docs.

---

## Plan Self-Review

- Spec coverage: provider preset, Kimi model `kimi-k2.6`, OpenAI-compatible backend, CLI flags, secret handling, word budget, quality checks, final validation, tests, and README are covered.
- Completion scan: every task includes concrete files, tests, commands, and expected results.
- Type consistency: `TaskConfig`, `ResolvedLLMConfig`, `AgentBackend`, `AgentRequest`, and worker signatures are consistent with current code and planned additions.
