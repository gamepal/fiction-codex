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
