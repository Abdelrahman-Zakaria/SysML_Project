"""Central configuration for Gemini and the bounded agent."""
from __future__ import annotations
import os

DEFAULT_MODEL = "gemini-3.5-flash-lite"
DEFAULT_FALLBACK_MODELS = ("gemini-3.6-flash", "gemini-3.1-flash-lite")
SYSTEM_INSTRUCTION_VERSION = "week3-safe-agent-v2"


def parse_fallback_models(value: str | None = None) -> list[str]:
    raw = value if value is not None else os.getenv("GEMINI_FALLBACK_MODELS", "")
    models = [item.strip() for item in raw.split(",") if item.strip()]
    if not models:
        models = list(DEFAULT_FALLBACK_MODELS)
    # Preserve order while removing duplicates and the primary model.
    primary = os.getenv("GEMINI_MODEL", DEFAULT_MODEL).strip()
    return list(dict.fromkeys(model for model in models if model != primary))
