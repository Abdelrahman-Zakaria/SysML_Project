"""Provider-neutral structures shared by real and fake model providers."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any


@dataclass
class ToolCall:
    name: str
    arguments: Any
    call_id: str


@dataclass
class ParsedTurn:
    interaction_id: str | None = None
    tool_calls: list[ToolCall] = field(default_factory=list)
    final_text: str = ""


class ProviderUnavailable(RuntimeError):
    def __init__(self, message: str, *, error_code: str | int | None = None):
        super().__init__(message)
        self.error_code = str(error_code) if error_code is not None else None


class TimeBudgetExceeded(RuntimeError):
    pass
