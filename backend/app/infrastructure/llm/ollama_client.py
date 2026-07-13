"""Ollama LLM client — supports chat, json mode, and vision (base64 images)."""

from __future__ import annotations

import base64
import json
import logging
import time
from typing import Any

import httpx

from app.application.ports.llm import (
    LLM,
    LLMMessage,
    LLMResponse,
    LLMUsage,
)
from app.settings import get_settings

logger = logging.getLogger(__name__)


class OllamaLLM:
    """Ollama HTTP client. Multi-modal: pass images_b64 in LLMMessage."""

    def __init__(self, base_url: str | None = None, default_timeout_s: int = 180) -> None:
        s = get_settings()
        self._base = base_url or s.ollama_base
        self._timeout = default_timeout_s or s.ollama_timeout_s

    async def chat(
        self,
        messages: list[LLMMessage],
        *,
        model: str,
        temperature: float = 0.0,
        json_mode: bool = False,
        timeout_s: int | None = None,
    ) -> LLMResponse:
        timeout = httpx.Timeout(timeout_s or self._timeout, connect=10.0)
        body = self._build_body(messages, model=model, temperature=temperature, json_mode=json_mode)
        url = f"{self._base}/api/chat"
        t0 = time.time()
        async with httpx.AsyncClient(timeout=timeout) as client:
            r = await client.post(url, json=body)
            r.raise_for_status()
            data = r.json()
        text = (data.get("message") or {}).get("content", "")
        usage = LLMUsage(
            prompt_tokens=int(data.get("prompt_eval_count") or 0),
            completion_tokens=int(data.get("eval_count") or 0),
            total_tokens=int(data.get("prompt_eval_count") or 0) + int(data.get("eval_count") or 0),
        )
        parsed: Any = None
        if json_mode and text:
            parsed = self._safe_parse_json(text)
        return LLMResponse(
            text=text,
            parsed=parsed,
            model=data.get("model", model),
            usage=usage,
            latency_ms=int((time.time() - t0) * 1000),
            raw=data,
        )

    @staticmethod
    def _build_body(
        messages: list[LLMMessage], *, model: str, temperature: float, json_mode: bool
    ) -> dict[str, Any]:
        msgs: list[dict[str, Any]] = []
        for m in messages:
            entry: dict[str, Any] = {"role": m.role.value, "content": m.content}
            if m.images_b64:
                entry["images"] = m.images_b64
            msgs.append(entry)
        body: dict[str, Any] = {
            "model": model,
            "messages": msgs,
            "stream": False,
            "options": {"temperature": temperature},
        }
        if json_mode:
            body["format"] = "json"
        return body

    @staticmethod
    def _safe_parse_json(text: str) -> Any | None:
        """Tolerate code fences; return dict/list or None."""
        s = text.strip()
        if s.startswith("```"):
            s = s.strip("`")
            if s.startswith("json"):
                s = s[4:]
        try:
            return json.loads(s)
        except json.JSONDecodeError:
            # Try to find the first { ... } or [ ... ]
            for opener, closer in [("{", "}"), ("[", "]")]:
                i = s.find(opener)
                j = s.rfind(closer)
                if i != -1 and j != -1 and j > i:
                    try:
                        return json.loads(s[i : j + 1])
                    except json.JSONDecodeError:
                        continue
            return None

    @staticmethod
    def png_b64(image_bytes: bytes) -> str:
        return base64.b64encode(image_bytes).decode("ascii")
