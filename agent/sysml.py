"""Typed SysML operation proposals with conservative local validation.

No model is changed. Official validation is only reported when a configured
external validator actually returns a successful result.
"""
from __future__ import annotations
from copy import deepcopy
from dataclasses import dataclass, asdict
from typing import Any
import re

from .model_data import (
    MODEL_ID, ELEMENTS, REQUIREMENTS, CONNECTIONS,
    ALLOWED_ELEMENT_TYPES, ALLOWED_RELATIONSHIPS, normalize_id,
    build_model_snapshot,
)
from .validators import default_validator_backend, render_sysml_text, run_validator

MODEL = build_model_snapshot()  # Read-only snapshot for compatibility with earlier demos.
ALLOWED_OPERATIONS = {"add_component", "connect_components", "satisfy_requirement"}
ID_PATTERN = re.compile(r"^[A-Z]{2,5}-\d{3}$")


@dataclass
class OperationCandidate:
    operation: str
    element_id: str | None = None
    element_name: str | None = None
    element_type: str | None = None
    source_id: str | None = None
    target_id: str | None = None
    relationship_type: str | None = None
    requirement_id: str | None = None

    @classmethod
    def from_dict(cls, raw: Any) -> "OperationCandidate":
        if not isinstance(raw, dict):
            raise ValueError("Candidate must be a JSON object.")
        allowed = set(cls.__dataclass_fields__)
        extra = set(raw) - allowed
        if extra:
            raise ValueError(f"Unexpected candidate fields: {sorted(extra)}")
        if not isinstance(raw.get("operation"), str) or not raw["operation"].strip():
            raise ValueError("'operation' must be a non-empty string.")
        normalized = dict(raw)
        normalized["operation"] = normalized["operation"].strip().lower()
        for field_name in ("element_id", "source_id", "target_id", "requirement_id"):
            value = normalized.get(field_name)
            if value is not None:
                if not isinstance(value, str) or not value.strip():
                    raise ValueError(f"'{field_name}' must be a non-empty string when supplied.")
                normalized[field_name] = normalize_id(value)
        for field_name in ("element_name", "element_type", "relationship_type"):
            value = normalized.get(field_name)
            if value is not None and (not isinstance(value, str) or not value.strip()):
                raise ValueError(f"'{field_name}' must be a non-empty string when supplied.")
            if isinstance(value, str):
                normalized[field_name] = value.strip()
        return cls(**normalized)

    def apply_to_copy(self) -> dict:
        """Apply the proposed operation to a temporary copy, never global data."""
        model_copy = deepcopy(MODEL)
        if self.operation == "add_component":
            model_copy["elements"][self.element_id] = {
                "name": self.element_name,
                "kind": "part",
                "type": self.element_type,
            }
        elif self.operation == "connect_components":
            model_copy["connections"].append({
                "source": self.source_id,
                "target": self.target_id,
                "kind": self.relationship_type,
            })
        elif self.operation == "satisfy_requirement":
            requirement = model_copy["requirements"].get(self.requirement_id)
            if requirement and self.element_id not in requirement["satisfied_by"]:
                requirement["satisfied_by"].append(self.element_id)
        return model_copy

    def validate_locally(self) -> dict:
        if self.operation not in ALLOWED_OPERATIONS:
            return {"status": "rejected", "reason": f"Unsupported operation '{self.operation}'."}
        if self.operation == "add_component":
            if not all(isinstance(value, str) and value.strip() for value in (self.element_id, self.element_name, self.element_type)):
                return {"status": "rejected", "reason": "add_component requires element_id, element_name, and element_type."}
            if not ID_PATTERN.fullmatch(self.element_id):
                return {"status": "rejected", "reason": "element_id must match the expected ID format, for example THM-001."}
            if self.element_type not in ALLOWED_ELEMENT_TYPES:
                return {"status": "rejected", "reason": f"Unsupported element_type '{self.element_type}'."}
            if self.element_id in MODEL["elements"]:
                return {"status": "rejected", "reason": f"Element ID {self.element_id} already exists."}
            if any(e["name"].casefold() == self.element_name.casefold() for e in MODEL["elements"].values()):
                return {"status": "rejected", "reason": "An element with this name already exists."}
            return {"status": "locally_valid", "reason": "Required fields are present and the ID, name, and element type pass local checks."}
        if self.operation == "connect_components":
            if not all((self.source_id, self.target_id, self.relationship_type)):
                return {"status": "rejected", "reason": "connect_components requires source_id, target_id, and relationship_type."}
            if self.relationship_type not in ALLOWED_RELATIONSHIPS:
                return {"status": "rejected", "reason": f"Unsupported relationship_type '{self.relationship_type}'."}
            if self.source_id not in MODEL["elements"] or self.target_id not in MODEL["elements"]:
                return {"status": "rejected", "reason": "Both endpoints must exist in the current model."}
            if self.source_id == self.target_id:
                return {"status": "rejected", "reason": "A component cannot be connected to itself in this demo."}
            duplicate = any(c["source"] == self.source_id and c["target"] == self.target_id and c["kind"] == self.relationship_type for c in MODEL["connections"])
            if duplicate:
                return {"status": "rejected", "reason": "This connection already exists."}
            return {"status": "locally_valid", "reason": "Both endpoints exist and the relationship is allowed and not duplicated."}
        if self.operation == "satisfy_requirement":
            if not self.requirement_id or not self.element_id:
                return {"status": "rejected", "reason": "satisfy_requirement requires requirement_id and element_id."}
            if self.requirement_id not in REQUIREMENTS:
                return {"status": "rejected", "reason": f"Unknown requirement '{self.requirement_id}'."}
            if self.element_id not in MODEL["elements"]:
                return {"status": "rejected", "reason": f"Unknown element '{self.element_id}'."}
            return {"status": "locally_valid", "reason": "Requirement and element references exist locally."}
        return {"status": "rejected", "reason": "Unsupported operation."}


def inspect_model() -> dict:
    return deepcopy(MODEL)


def validate_candidate(raw: Any, backend=None) -> dict:
    try:
        candidate = OperationCandidate.from_dict(raw)
    except (TypeError, ValueError) as exc:
        return {
            "status": "rejected", "reason": str(exc),
            "official_validation": "not_run", "engineering_result": "REJECTED",
        }
    local = candidate.validate_locally()
    if local["status"] != "locally_valid":
        return {
            "candidate": asdict(candidate), "local_validation": local,
            "official_validation": "not_run", "engineering_result": "REJECTED",
            "note": "No model change was applied.",
        }

    model_copy = candidate.apply_to_copy()
    sysml_text = render_sysml_text(model_copy)
    validation = run_validator(backend or default_validator_backend(), sysml_text)
    if validation.status == "passed":
        engineering_result = f"VALIDATED_BY_{validation.backend_name.upper()}"
        official_validation = "passed"
    elif validation.status == "failed":
        engineering_result = "REJECTED"
        official_validation = "failed"
    else:
        engineering_result = "PROPOSAL_ONLY"
        official_validation = validation.status

    return {
        "candidate": asdict(candidate),
        "local_validation": local,
        "official_validation": official_validation,
        "validator_backend": validation.backend_name,
        "validator_diagnostics": validation.diagnostics,
        "engineering_result": engineering_result,
        "sysml_text_preview": sysml_text,
        "note": "The proposed operation was applied only to a temporary copy. The active demonstration model was not modified.",
    }
