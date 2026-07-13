"""LLM port — chat/json/vision calls to the underlying model provider."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Protocol, runtime_checkable


class LLMRole(str, Enum):
    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"


@dataclass
class LLMMessage:
    role: LLMRole
    content: str
    images_b64: list[str] = field(default_factory=list)  # base64-encoded PNG/JPEG
    name: str | None = None


@dataclass
class LLMUsage:
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0


@runtime_checkable
class LLM(Protocol):
    """LLM adapter. All agents depend on this; the Ollama client implements it."""

    def chat(
        self,
        messages: list[LLMMessage],
        *,
        model: str,
        temperature: float = 0.0,
        json_mode: bool = False,
        timeout_s: int | None = None,
    ) -> "LLMResponse":
        ...


@dataclass
class LLMResponse:
    text: str
    parsed: Any = None  # populated if json_mode=True and parseable
    model: str = ""
    usage: LLMUsage = field(default_factory=LLMUsage)
    latency_ms: int = 0
    raw: dict = field(default_factory=dict)
