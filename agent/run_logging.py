"""Append observable run metadata to JSONL; never logs hidden model reasoning or API keys."""
from __future__ import annotations
from datetime import datetime, timezone
from pathlib import Path
import json
from .config import SYSTEM_INSTRUCTION_VERSION


def append_run_log(result: dict, request: str, path: str = "logs/runs.jsonl") -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    record = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "system_instruction_version": SYSTEM_INSTRUCTION_VERSION,
        "model_used": result.get("model_used"),
        "retries": result.get("retries", 0),
        "fallback_used": result.get("fallback_used", False),
        "elapsed_seconds": result.get("elapsed_seconds"),
        "request": request,
        "tool_calls": [
            {"name": item.get("tool"), "arguments": item.get("arguments"), "result_status": item.get("status")}
            for item in result.get("observations", [])
        ],
        "final_status": result.get("status"),
    }
    with target.open("a", encoding="utf-8") as file:
        file.write(json.dumps(record, ensure_ascii=False) + "\n")
