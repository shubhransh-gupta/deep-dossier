"""
Unified multi-provider LLM interface supporting Gemini, OpenAI, Anthropic, DeepSeek, Nemotron, and Ollama.
"""

import os
import json
import logging
from typing import Optional, Dict, Any, List, Tuple
import requests

logger = logging.getLogger(__name__)


class UnifiedLLM:
    """
    Universal LLM client that routes requests to:
    - Google Gemini (SDK with REST fallback)
    - OpenAI (GPT-4o, o1, o3-mini, etc.)
    - Anthropic (Claude 3.5 Sonnet, Claude 3.7 Sonnet, etc.)
    - OpenAI-Compatible endpoints (OpenRouter, DeepSeek, NVIDIA Nemotron, Ollama, vLLM)
    """

    def __init__(
        self,
        provider: Optional[str] = None,
        model: Optional[str] = None,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        timeout: int = 60,
    ):
        self.api_key = api_key
        self.base_url = base_url
        self.timeout = timeout
        self.provider, self.model = self._resolve_provider_and_model(provider, model, base_url)
        self._resolve_api_key()

    def _resolve_provider_and_model(
        self,
        provider: Optional[str],
        model: Optional[str],
        base_url: Optional[str] = None,
    ) -> Tuple[str, str]:
        """Auto-detect provider based on model name, base_url, or available environment variables."""
        if provider:
            p = provider.lower().strip()
            m = model or self._default_model_for_provider(p)
            return p, m

        # If custom base_url provided without provider, determine if Ollama or generic OpenAI-compatible
        if base_url:
            b_low = base_url.lower()
            if "11434" in b_low or "ollama" in b_low:
                return "ollama", model or "llama3.2"
            return "openai", model or "default"

        m = (model or "").lower()
        if "claude" in m:
            return "anthropic", model or self._default_model_for_provider("anthropic")
        if any(x in m for x in ["gpt", "o1", "o3", "chatgpt"]):
            return "openai", model or self._default_model_for_provider("openai")
        if "gemini" in m:
            return "gemini", model or self._default_model_for_provider("gemini")
        if "deepseek" in m:
            return "deepseek", model or self._default_model_for_provider("deepseek")
        if "nemotron" in m or "nvidia" in m:
            return "nvidia", model or self._default_model_for_provider("nvidia")
        if any(x in m for x in ["llama", "mistral", "qwen", "phi"]):
            return "ollama", model or "llama3.2"

        # Check environment variable presence in priority order
        if os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY"):
            return "gemini", model or self._default_model_for_provider("gemini")
        if os.getenv("OPENAI_API_KEY"):
            return "openai", model or self._default_model_for_provider("openai")
        if os.getenv("ANTHROPIC_API_KEY"):
            return "anthropic", model or self._default_model_for_provider("anthropic")
        if os.getenv("OPENROUTER_API_KEY"):
            return "openrouter", model or self._default_model_for_provider("openrouter")
        if os.getenv("DEEPSEEK_API_KEY"):
            return "deepseek", model or self._default_model_for_provider("deepseek")
        if os.getenv("NVIDIA_API_KEY"):
            return "nvidia", model or self._default_model_for_provider("nvidia")

        return "gemini", model or self._default_model_for_provider("gemini")

    def _default_model_for_provider(self, provider: str) -> str:
        defaults = {
            "gemini": "gemini-3-flash-preview",
            "openai": "gpt-4o",
            "anthropic": "claude-3-5-sonnet-20241022",
            "openrouter": "meta-llama/llama-3.3-70b-instruct",
            "deepseek": "deepseek-chat",
            "nvidia": "nvidia/nemotron-4-340b-instruct",
            "ollama": "llama3.2",
        }
        return defaults.get(provider, "gemini-3-flash-preview")

    def _resolve_api_key(self):
        if self.api_key:
            return

        if self.provider == "gemini":
            self.api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
            return

        key_map = {
            "openai": "OPENAI_API_KEY",
            "anthropic": "ANTHROPIC_API_KEY",
            "openrouter": "OPENROUTER_API_KEY",
            "deepseek": "DEEPSEEK_API_KEY",
            "nvidia": "NVIDIA_API_KEY",
        }
        env_var = key_map.get(self.provider)
        if env_var:
            self.api_key = os.getenv(env_var)

    def generate(self, prompt: str, system_instruction: Optional[str] = None) -> str:
        """Dispatch generation to appropriate provider implementation."""
        # If a base_url was supplied, route to openai-compatible regardless of provider tag unless anthropic/gemini was explicit
        if self.base_url and self.provider not in ("gemini", "anthropic"):
            return self._call_openai_compatible(prompt, system_instruction)

        if self.provider == "gemini":
            return self._call_gemini(prompt, system_instruction)
        elif self.provider == "anthropic":
            return self._call_anthropic(prompt, system_instruction)
        elif self.provider in ("openai", "openrouter", "deepseek", "nvidia", "ollama") or self.base_url:
            return self._call_openai_compatible(prompt, system_instruction)
        else:
            return self._call_gemini(prompt, system_instruction)

    def _call_gemini(self, prompt: str, system_instruction: Optional[str]) -> str:
        models_to_try = [
            self.model,
            "gemini-3-flash-preview",
            "gemini-3.8-flash",
            "gemini-2.5-flash",
            "gemini-flash-latest",
        ]
        unique_models = [m for m in dict.fromkeys(models_to_try) if m]

        last_error = None
        for m in unique_models:
            # 1. Try google-genai SDK
            try:
                from google import genai
                from google.genai import types

                client_kwargs = {}
                if self.api_key:
                    client_kwargs["api_key"] = self.api_key
                client = genai.Client(**client_kwargs)

                cfg = {}
                if system_instruction:
                    cfg["system_instruction"] = system_instruction
                res = client.models.generate_content(
                    model=m,
                    contents=prompt,
                    config=types.GenerateContentConfig(**cfg) if cfg else None,
                )
                if res and res.text:
                    return res.text
            except Exception as e:
                logger.debug(f"Gemini SDK generation failed with model '{m}': {e}")
                last_error = e

            # 2. Try REST API with model fallback
            try:
                api_key_query = f"?key={self.api_key}" if self.api_key else ""
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent{api_key_query}"
                contents = []
                if system_instruction:
                    contents.append({"role": "user", "parts": [{"text": f"SYSTEM: {system_instruction}"}]})
                contents.append({"role": "user", "parts": [{"text": prompt}]})
                resp = requests.post(url, json={"contents": contents}, timeout=self.timeout)
                if resp.status_code == 200:
                    data = resp.json()
                    candidates = data.get("candidates", [])
                    if candidates and "content" in candidates[0]:
                        parts = candidates[0]["content"].get("parts", [])
                        if parts and "text" in parts[0]:
                            return parts[0]["text"]
                last_error = f"{m} HTTP {resp.status_code}: {resp.text[:100]}"
            except Exception as e:
                logger.debug(f"Gemini REST fallback failed with model '{m}': {e}")
                last_error = e

        raise RuntimeError(f"All Gemini models failed. Last error: {last_error}")

    def _call_anthropic(self, prompt: str, system_instruction: Optional[str]) -> str:
        url = "https://api.anthropic.com/v1/messages"
        headers = {
            "x-api-key": self.api_key or "",
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        }
        payload = {
            "model": self.model,
            "max_tokens": 4096,
            "messages": [{"role": "user", "content": prompt}],
        }
        if system_instruction:
            payload["system"] = system_instruction

        resp = requests.post(url, json=payload, headers=headers, timeout=self.timeout)
        if resp.status_code != 200:
            raise RuntimeError(f"Anthropic API error HTTP {resp.status_code}: {resp.text}")

        data = resp.json()
        content = data.get("content", [])
        # Iterate through content blocks to find text (handles thinking/tool blocks in Claude 3.7)
        for block in content:
            if isinstance(block, dict) and block.get("type") == "text":
                return block.get("text", "")
            elif isinstance(block, dict) and "text" in block:
                return block.get("text", "")

        return ""

    def _call_openai_compatible(self, prompt: str, system_instruction: Optional[str]) -> str:
        endpoint_map = {
            "openai": "https://api.openai.com/v1/chat/completions",
            "openrouter": "https://openrouter.ai/api/v1/chat/completions",
            "deepseek": "https://api.deepseek.com/v1/chat/completions",
            "nvidia": "https://integrate.api.nvidia.com/v1/chat/completions",
            "ollama": "http://localhost:11434/v1/chat/completions",
        }

        if self.base_url:
            url = self.base_url.rstrip("/")
            if not url.endswith("/chat/completions"):
                url = f"{url}/chat/completions"
        else:
            url = endpoint_map.get(self.provider, "https://api.openai.com/v1/chat/completions")

        headers = {
            "Content-Type": "application/json",
        }
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"

        messages = []
        if system_instruction:
            messages.append({"role": "system", "content": system_instruction})
        messages.append({"role": "user", "content": prompt})

        payload = {
            "model": self.model,
            "messages": messages,
        }

        resp = requests.post(url, json=payload, headers=headers, timeout=self.timeout)
        if resp.status_code != 200:
            raise RuntimeError(f"OpenAI-compatible endpoint '{url}' error HTTP {resp.status_code}: {resp.text}")

        data = resp.json()
        choices = data.get("choices", [])
        if not choices:
            raise RuntimeError(f"No choices returned from LLM endpoint: {data}")

        message = choices[0].get("message", {})
        content = message.get("content") or message.get("reasoning_content") or ""
        if isinstance(content, list):
            content = "".join([c.get("text", "") if isinstance(c, dict) else str(c) for c in content])
        return str(content)
