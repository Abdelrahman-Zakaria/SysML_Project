
import re
from pathlib import Path

from models import ModelSummary


MODEL_DIR = Path(__file__).parent / "data"

MODEL_FILES = {
    "VehicleSystem": MODEL_DIR / "VehicleSystem.sysml"
}


def extract_names(pattern: str, source: str) -> list[str]:
    """Extract declaration names using a supported regex pattern."""
    return re.findall(pattern, source, flags=re.MULTILINE)


def parse_sysml_model(source: str) -> dict:
    """Parse the supported subset of the synthetic SysML model."""

    return {
        "parts": extract_names(
            r"\bpart\s+def\s+([A-Za-z_]\w*)",
            source
        ),
        "attributes": extract_names(
            r"\battribute\s+([A-Za-z_]\w*)\s*:",
            source
        ),
        "ports": extract_names(
            r"\bport\s+([A-Za-z_]\w*)",
            source
        ),
        "connections": extract_names(
            r"\bconnection\s+([A-Za-z_]\w*)\s*;",
            source
        ),
        "actions": extract_names(
            r"\baction\s+def\s+([A-Za-z_]\w*)",
            source
        )
    }


def get_sysml_model_summary(model_name: str) -> dict:
    """Read an allowlisted model and return its structured summary."""

    if model_name not in MODEL_FILES:
        raise ValueError(f"Unsupported model: {model_name}")

    model_path = MODEL_FILES[model_name]

    if not model_path.is_file():
        raise FileNotFoundError(
            f"Model file not found: {model_path.name}"
        )

    source = model_path.read_text(encoding="utf-8")

    if not source.strip():
        raise ValueError("The SysML model file is empty.")

    parsed = parse_sysml_model(source)

    summary = ModelSummary(
        model_name=model_name,
        status="success",
        parts=parsed["parts"],
        attributes=parsed["attributes"],
        ports=parsed["ports"],
        connections=parsed["connections"],
        actions=parsed["actions"],
        parts_count=len(parsed["parts"]),
        attributes_count=len(parsed["attributes"]),
        ports_count=len(parsed["ports"]),
        connections_count=len(parsed["connections"]),
        actions_count=len(parsed["actions"])
    )

    return summary.model_dump()