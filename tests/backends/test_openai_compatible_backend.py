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
                choices=[
                    SimpleNamespace(
                        message=SimpleNamespace(content=""),
                        finish_reason="stop",
                    )
                ],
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
