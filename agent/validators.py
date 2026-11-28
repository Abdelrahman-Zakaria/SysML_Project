"""Pluggable SysML text validator backends.

The repository does not bundle an OMG SysML v2 compiler. Without a configured
external command, validation remains unavailable and candidates stay proposals.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from pathlib import Path
from typing import Protocol
import os
import re
import shlex
import subprocess
import tempfile


@dataclass
class ValidationResult:
    status: str  # passed | failed | error | unavailable
    backend_name: str
    diagnostics: list[str] = field(default_factory=list)


class ValidatorBackend(Protocol):
    name: str
    def validate(self, sysml_text: str) -> ValidationResult: ...


class UnavailableValidatorBackend:
    name = "not_configured"
    def validate(self, sysml_text: str) -> ValidationResult:
        return ValidationResult("unavailable", self.name, ["No external SysML validator is configured."])


class OmgPilotValidator:
    """Adapter for a user-configured CLI wrapper around an OMG SysML v2 tool.

    SYSML_VALIDATOR_CMD must contain the executable and any fixed arguments.
    The generated temporary .sysml file path is appended as the final argument.
    The command itself is not bundled or assumed to be installed.
    """
    name = "omg_pilot_cli"

    def __init__(self, command: str | None = None, timeout_seconds: float = 30.0):
        self.command = command if command is not None else os.getenv("SYSML_VALIDATOR_CMD", "")
        self.timeout_seconds = timeout_seconds

    def validate(self, sysml_text: str) -> ValidationResult:
        if not self.command.strip():
            return ValidationResult("unavailable", self.name, ["SYSML_VALIDATOR_CMD is not configured."])
        command = shlex.split(self.command, posix=(os.name != "nt"))
        if not command:
            return ValidationResult("unavailable", self.name, ["Validator command is empty."])
        with tempfile.TemporaryDirectory(prefix="sysml_validation_") as temp_dir:
            source_path = Path(temp_dir) / "candidate.sysml"
            source_path.write_text(sysml_text, encoding="utf-8")
            try:
                completed = subprocess.run(
                    [*command, str(source_path)], capture_output=True, text=True,
                    timeout=self.timeout_seconds, check=False,
                )
            except FileNotFoundError:
                return ValidationResult("unavailable", self.name, ["Configured validator executable was not found."])
            except subprocess.TimeoutExpired:
                return ValidationResult("error", self.name, [f"Validator timed out after {self.timeout_seconds:g} seconds."])
            except Exception as exc:
                return ValidationResult("error", self.name, [f"Validator execution failed: {type(exc).__name__}."])
            output = "\n".join(part.strip() for part in (completed.stdout, completed.stderr) if part.strip())
            diagnostics = [line for line in output.splitlines() if line.strip()]
            if completed.returncode == 0:
                return ValidationResult("passed", self.name, diagnostics or ["Validator exited successfully."])
            return ValidationResult("failed", self.name, diagnostics or [f"Validator exited with code {completed.returncode}."])


def default_validator_backend() -> ValidatorBackend:
    command = os.getenv("SYSML_VALIDATOR_CMD", "").strip()
    return OmgPilotValidator(command) if command else UnavailableValidatorBackend()


def _identifier(value: str) -> str:
    token = re.sub(r"[^A-Za-z0-9_]", "_", value).strip("_")
    if not token or token[0].isdigit():
        token = "element_" + token
    return token[:1].lower() + token[1:]


def render_sysml_text(model_copy: dict) -> str:
    """Render a conservative SysML v2-style textual preview for validation."""
    lines = ["package EVModel {"]
    seen_types = sorted({element["type"] for element in model_copy["elements"].values()})
    for type_name in seen_types:
        lines.append(f"    part def {type_name};")
    element_variables = {element_id: _identifier(element["name"]) for element_id, element in model_copy["elements"].items()}
    requirement_variables = {requirement_id: _identifier(requirement_id.replace("-", "_")) for requirement_id in model_copy.get("requirements", {})}
    for element_id, element in model_copy["elements"].items():
        variable = element_variables[element_id]
        lines.append(f"    part {variable} : {element['type']}; // {element_id}")
    for connection in model_copy["connections"]:
        lines.append(f"    connect {element_variables[connection['source']]} to {element_variables[connection['target']]};")
    for requirement_id, requirement in model_copy.get("requirements", {}).items():
        text = requirement.get("text", "").replace("*/", "* /")
        requirement_name = requirement_variables[requirement_id]
        lines.append(f"    requirement def {requirement_name} {{ doc /* {text} */ }} // {requirement_id}")
        for element_id in requirement.get("satisfied_by", []):
            if element_id in element_variables:
                lines.append(f"    satisfy {requirement_name} by {element_variables[element_id]};")
    lines.append("}")
    return "\n".join(lines)


def run_validator(backend: ValidatorBackend, sysml_text: str) -> ValidationResult:
    try:
        result = backend.validate(sysml_text)
        if not isinstance(result, ValidationResult):
            return ValidationResult("error", getattr(backend, "name", "unknown"), ["Validator returned an invalid result object."])
        if result.status not in {"passed", "failed", "error", "unavailable"}:
            return ValidationResult("error", result.backend_name, ["Validator returned an unsupported status."])
        return result
    except Exception as exc:
        return ValidationResult("error", getattr(backend, "name", "unknown"), [f"Validator raised {type(exc).__name__}."])
