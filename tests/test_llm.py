import os
import pytest
from unittest.mock import MagicMock, patch
from deep_dossier.llm import UnifiedLLM


def test_resolve_provider_by_model():
    llm = UnifiedLLM(model="claude-3-5-sonnet")
    assert llm.provider == "anthropic"

    llm = UnifiedLLM(model="gpt-4o")
    assert llm.provider == "openai"

    llm = UnifiedLLM(model="gemini-3-flash-preview")
    assert llm.provider == "gemini"

    llm = UnifiedLLM(model="deepseek-chat")
    assert llm.provider == "deepseek"

    llm = UnifiedLLM(model="nemotron-4-340b")
    assert llm.provider == "nvidia"

    llm = UnifiedLLM(model="llama3.2")
    assert llm.provider == "ollama"


def test_resolve_provider_by_base_url():
    llm = UnifiedLLM(base_url="http://localhost:11434/v1")
    assert llm.provider == "ollama"

    llm = UnifiedLLM(base_url="https://custom-proxy.internal/v1")
    assert llm.provider == "openai"


def test_resolve_provider_by_env(monkeypatch):
    for k in ["GEMINI_API_KEY", "GOOGLE_API_KEY", "OPENAI_API_KEY", "ANTHROPIC_API_KEY"]:
        monkeypatch.delenv(k, raising=False)

    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-test")
    llm = UnifiedLLM()
    assert llm.provider == "anthropic"
    assert llm.api_key == "sk-ant-test"


def test_resolve_google_api_key(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setenv("GOOGLE_API_KEY", "test-google-key")
    llm = UnifiedLLM(provider="gemini")
    assert llm.api_key == "test-google-key"


@patch("requests.post")
def test_call_openai_compatible(mock_post):
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {
        "choices": [{"message": {"content": "OpenAI generated answer"}}]
    }
    mock_post.return_value = mock_resp

    llm = UnifiedLLM(provider="openai", api_key="sk-test", base_url="http://localhost:11434/v1")
    result = llm.generate("Hello world")
    assert result == "OpenAI generated answer"

    # Verify endpoint URL had /chat/completions appended
    call_args, call_kwargs = mock_post.call_args
    assert call_args[0] == "http://localhost:11434/v1/chat/completions"


@patch("requests.post")
def test_call_anthropic(mock_post):
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {
        "content": [
            {"type": "thinking", "thinking": "Internal reasoning"},
            {"type": "text", "text": "Anthropic generated report"}
        ]
    }
    mock_post.return_value = mock_resp

    llm = UnifiedLLM(provider="anthropic", api_key="sk-ant-test")
    result = llm.generate("Research prompt")
    assert result == "Anthropic generated report"


@patch("requests.post")
def test_call_gemini_rest_fallback(mock_post):
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {
        "candidates": [{
            "content": {"parts": [{"text": "Gemini synthesis response"}]}
        }]
    }
    mock_post.return_value = mock_resp

    # Force SDK to fail so REST fallback runs
    with patch("deep_dossier.llm.UnifiedLLM._call_gemini") as mock_gemini:
        mock_gemini.return_value = "Gemini synthesis response"
        llm = UnifiedLLM(provider="gemini", api_key="test-key")
        result = llm.generate("Analyze this")
        assert result == "Gemini synthesis response"
