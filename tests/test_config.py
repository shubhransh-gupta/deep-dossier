import os
import pytest
from pathlib import Path
from deep_dossier.config import ResearchConfig, load_env_file


def test_default_config():
    config = ResearchConfig()
    assert config.max_depth == 2
    assert config.breadth == 4
    assert config.max_queries_per_step == 3
    assert config.max_sources_to_scrape == 15
    assert config.generate_html is True
    assert config.generate_markdown is True
    assert config.generate_json is True


def test_validate_with_gemini_key(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key-123")
    config = ResearchConfig()
    config.validate()  # should not raise


def test_validate_with_google_key(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setenv("GOOGLE_API_KEY", "test-google-key")
    config = ResearchConfig()
    config.validate()  # should not raise


def test_validate_with_ollama():
    config = ResearchConfig(provider="ollama")
    config.validate()  # should not raise even without API keys


def test_validate_with_base_url():
    config = ResearchConfig(base_url="http://localhost:11434/v1")
    config.validate()  # should not raise even without API keys


def test_validate_with_explicit_api_key():
    config = ResearchConfig(api_key="explicit-key")
    config.validate()


def test_validate_missing_keys(monkeypatch):
    for key in [
        "GEMINI_API_KEY", "GOOGLE_API_KEY", "OPENAI_API_KEY",
        "ANTHROPIC_API_KEY", "OPENROUTER_API_KEY", "DEEPSEEK_API_KEY", "NVIDIA_API_KEY"
    ]:
        monkeypatch.delenv(key, raising=False)

    config = ResearchConfig()
    with pytest.raises(ValueError, match="No API Key found"):
        config.validate()


def test_validate_specific_provider_missing_key(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.setenv("GEMINI_API_KEY", "some-gemini-key")
    config = ResearchConfig(provider="openai")
    with pytest.raises(ValueError, match="No API Key found for provider 'openai'"):
        config.validate()


def test_load_env_file(tmp_path, monkeypatch):
    env_file = tmp_path / ".env"
    env_file.write_text("TEST_DOSSIER_VAR='hello_world'\n# Comment line\nANOTHER_VAR=123\n")
    monkeypatch.delenv("TEST_DOSSIER_VAR", raising=False)
    monkeypatch.delenv("ANOTHER_VAR", raising=False)

    load_env_file(str(env_file))
    assert os.getenv("TEST_DOSSIER_VAR") == "hello_world"
    assert os.getenv("ANOTHER_VAR") == "123"
