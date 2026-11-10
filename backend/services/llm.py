"""
KnowVault V2 — Supreme Legal Advisor
====================================
services/llm.py — provider-agnostic LLM client.

Swap ONE env var (LLM_PROVIDER) and the whole app follows:
    local    -> Ollama (FREE, confidential: data never leaves the box)   [default]
    openai   -> OpenAI chat completions
    anthropic-> Anthropic Messages
    google   -> Google Gemini
    groq     -> Groq (fast, cheap)
    litellm  -> self-hosted LiteLLM gateway (unified keys)

Each provider exposes the SAME interface:
    complete(messages) -> str                 plain chat
    complete_json(messages, schema) -> dict   structured/forced JSON
    embed(text) -> list[float]                embeddings (local only in v0.1)

The legal advisor uses `complete_json` to get HARD CITATIONS back as
structured data (see agents/legal.py), which is the V2 differentiator.
"""
from __future__ import annotations

import json
import logging
from typing import Any, Dict, List, Optional

import httpx
from functools import lru_cache

from core.config import settings

log = logging.getLogger("knowvault.llm")


# ---------------------------------------------------------------------------
# Base client
# ---------------------------------------------------------------------------
class LLMError(RuntimeError):
    """Raised when a provider call fails (network, rate-limit, bad key)."""


class BaseLLM:
    provider: str = "base"

    async def complete(self, messages: List[Dict[str, str]], **kw) -> str:
        raise NotImplementedError

    async def complete_json(self, messages: List[Dict[str, str]], **kw) -> dict:
        """Ask the model for JSON back. Providers that can force JSON do;
        others get an instruction prompt and a tolerant JSON parser."""
        raise NotImplementedError

    async def embed(self, text: str) -> List[float]:
        raise NotImplementedError

    # -- helpers ---------------------------------------------------------
    @staticmethod
    def _parse_jsonish(text: str) -> dict:
        """Tolerant JSON extraction (strip code fences / leading prose)."""
        t = text.strip()
        if t.startswith("```"):
            t = t.split("```", 2)[1]
            if t.startswith("json"):
                t = t[4:]
        start = t.find("{")
        end = t.rfind("}")
        if start != -1 and end != -1 and end > start:
            t = t[start : end + 1]
        try:
            return json.loads(t)
        except Exception:
            raise LLMError(f"Model did not return parseable JSON: {text[:200]}…")


# ---------------------------------------------------------------------------
# Local (Ollama) — the privacy-first default
# ---------------------------------------------------------------------------
class OllamaLLM(BaseLLM):
    provider = "local"

    def __init__(self):
        self.base = settings.OLLAMA_BASE_URL.rstrip("/")
        self.model = settings.LLM_MODEL
        self.embed_model = settings.OLLAMA_EMBED_MODEL

    async def _chat(self, messages: List[Dict], format: Optional[str] = None) -> str:
        payload: Dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "options": {
                "temperature": settings.LLM_TEMPERATURE,
                "num_predict": settings.LLM_MAX_TOKENS,
            },
        }
        if format:  # "json" forces structured JSON on Ollama
            payload["format"] = format
        async with httpx.AsyncClient(timeout=settings.LLM_TIMEOUT_S) as client:
            r = await client.post(f"{self.base}/api/chat", json=payload)
            r.raise_for_status()
            return r.json()["message"]["content"]

    async def complete(self, messages, **kw):
        return await self._chat(messages)

    async def complete_json(self, messages, **kw):
        # Ollama natively supports format="json" for guaranteed valid JSON.
        raw = await self._chat(messages, format="json")
        return self._parse_jsonish(raw)

    async def embed(self, text: str) -> List[float]:
        async with httpx.AsyncClient(timeout=60) as client:
            r = await client.post(
                f"{self.base}/api/embeddings",
                json={"model": self.embed_model, "prompt": text},
            )
            r.raise_for_status()
            return r.json()["embedding"]


# ---------------------------------------------------------------------------
# Cloud providers (OpenAI-compatible shape)
# ---------------------------------------------------------------------------
class OpenAILLM(BaseLLM):
    provider = "openai"

    def __init__(self):
        self.api_key = settings.OPENAI_API_KEY
        if not self.api_key:
            raise LLMError("OPENAI_API_KEY not set")
        self.base = "https://api.openai.com/v1"
        self.model = settings.LLM_MODEL or "gpt-4o-mini"

    async def complete(self, messages, **kw):
        async with httpx.AsyncClient(timeout=settings.LLM_TIMEOUT_S) as client:
            r = await client.post(
                f"{self.base}/chat/completions",
                headers={"Authorization": f"Bearer {self.api_key}"},
                json={"model": self.model, "messages": messages, "temperature": settings.LLM_TEMPERATURE},
            )
            r.raise_for_status()
            return r.json()["choices"][0]["message"]["content"]

    async def complete_json(self, messages, **kw):
        messages = [*messages, {"role": "system", "content": "Return ONLY valid JSON. No prose."}]
        raw = await self.complete(messages)
        return self._parse_jsonish(raw)

    async def embed(self, text):  # pragma: no cover — not used in v0.1
        raise LLMError("OpenAI embed not wired in v0.1; use local provider")


class AnthropicLLM(BaseLLM):
    provider = "anthropic"

    def __init__(self):
        self.api_key = settings.ANTHROPIC_API_KEY
        if not self.api_key:
            raise LLMError("ANTHROPIC_API_KEY not set")
        self.model = settings.LLM_MODEL or "claude-3-5-haiku-latest"

    async def complete(self, messages, **kw):
        system = "\n".join(m["content"] for m in messages if m["role"] == "system")
        conv = [{"role": m["role"], "content": m["content"]} for m in messages if m["role"] != "system"]
        async with httpx.AsyncClient(timeout=settings.LLM_TIMEOUT_S) as client:
            r = await client.post(
                "https://api.anthropic.com/v1/messages",
                headers={"x-api-key": self.api_key, "anthropic-version": "2023-06-01"},
                json={"model": self.model, "system": system, "max_tokens": settings.LLM_MAX_TOKENS, "messages": conv},
            )
            r.raise_for_status()
            return r.json()["content"][0]["text"]

    async def complete_json(self, messages, **kw):
        raw = await self.complete(messages)
        return self._parse_jsonish(raw)

    async def embed(self, text):
        raise LLMError("anthropic embed not wired in v0.1; use local provider")


# Groq, Google and LiteLLM all speak OpenAI-compatible chat completions, so we
# reuse OpenAILLM's wire format with a different base URL + key.
class OpenAILikeLLM(OpenAILLM):
    """Base class for services that mimic the OpenAI chat shape."""


class GroqLLM(OpenAILikeLLM):
    provider = "groq"

    def __init__(self):
        self.api_key = settings.GROQ_API_KEY
        if not self.api_key:
            raise LLMError("GROQ_API_KEY not set")
        self.base = "https://api.groq.com/openai/v1"
        self.model = settings.LLM_MODEL or "llama-3.3-70b-versatile"


class GoogleLLM(OpenAILikeLLM):
    provider = "google"

    def __init__(self):
        self.api_key = settings.GOOGLE_API_KEY
        if not self.api_key:
            raise LLMError("GOOGLE_API_KEY not set")
        self.base = "https://generativelanguage.googleapis.com/v1beta/openai"
        self.model = settings.LLM_MODEL or "gemini-2.0-flash"


class LiteLLMLLM(OpenAILikeLLM):
    provider = "litellm"

    def __init__(self):
        self.api_key = settings.LITELLM_API_KEY or "sk-dummy"
        self.base = settings.LITELLM_BASE_URL.rstrip("/")
        if not self.base:
            raise LLMError("LITELLM_BASE_URL not set")
        self.model = settings.LLM_MODEL or "ollama/qwen2.5:latest"


# ---------------------------------------------------------------------------
# Factory
# ---------------------------------------------------------------------------
@lru_cache(maxsize=1)
def get_llm() -> BaseLLM:
    p = settings.LLM_PROVIDER.lower()
    factory = {
        "local": OllamaLLM,
        "openai": OpenAILLM,
        "anthropic": AnthropicLLM,
        "google": GoogleLLM,
        "groq": GroqLLM,
        "litellm": LiteLLMLLM,
    }
    cls = factory.get(p)
    if cls is None:
        log.warning("Unknown LLM_PROVIDER %r — falling back to local", p)
        cls = OllamaLLM
    try:
        return cls()
    except LLMError as e:  # pragma: no cover
        log.error("LLM init failed: %s — falling back to local", e)
        return OllamaLLM()