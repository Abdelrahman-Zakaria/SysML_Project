"""Deterministic local tools. The LLM never creates or changes these facts."""
from __future__ import annotations
from typing import Any
from .model_data import ELEMENTS, REQUIREMENTS, CONNECTIONS, connections_for, requirements_for, normalize_id
from .sysml import validate_candidate

ITEMS = {
    element_id: {
        "name": data["name"],
        "category": data["category"],
        "type": data["type"],
        "description": data["description"],
        "requirements": requirements_for(element_id),
        "connections": connections_for(element_id),
    }
    for element_id, data in ELEMENTS.items()
}
SUPPORTED_CONDITIONS = {"exists", "has_requirement", "has_connection"}


class ToolError(Exception):
    """Expected, safe tool failure returned as a rejected observation."""


def _require_nonempty_string(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ToolError(f"Invalid argument '{field}': expected a non-empty string.")
    return value.strip()


def list_available_items(category: str | None = None) -> dict:
    if category is not None:
        category = _require_nonempty_string(category, "category").lower()
        valid_categories = {item["category"] for item in ITEMS.values()}
        if category not in valid_categories:
            return {"status": "no_evidence", "message": "No items match the requested category.", "items": [], "count": 0}
    rows = [
        {"id": item_id, "name": data["name"], "category": data["category"], "type": data["type"]}
        for item_id, data in ITEMS.items()
        if category is None or data["category"] == category
    ]
    return {"status": "ok" if rows else "no_evidence", "items": rows, "count": len(rows)}


def get_metadata(item_id: str) -> dict:
    item_id = normalize_id(_require_nonempty_string(item_id, "item_id"))
    data = ITEMS.get(item_id)
    if data is None:
        return {"status": "no_evidence", "item_id": item_id, "message": "The requested element does not exist in the local model."}
    requirement_details = [
        {"id": requirement_id, **REQUIREMENTS[requirement_id]}
        for requirement_id in data["requirements"]
    ]
    return {
        "status": "ok",
        "item_id": item_id,
        **data,
        "requirement_details": requirement_details,
    }


def check_condition(item_id: str, condition: str) -> dict:
    item_id = normalize_id(_require_nonempty_string(item_id, "item_id"))
    condition = _require_nonempty_string(condition, "condition").lower()
    if condition not in SUPPORTED_CONDITIONS:
        raise ToolError(f"Unsupported condition '{condition}'. Supported: {', '.join(sorted(SUPPORTED_CONDITIONS))}.")
    data = ITEMS.get(item_id)
    if data is None:
        return {"status": "no_evidence", "item_id": item_id, "condition": condition, "message": "No matching element exists in the local model."}
    if condition == "exists":
        value, evidence = True, f"Element {item_id} is present in the local model."
    elif condition == "has_requirement":
        value = bool(requirements_for(item_id))
        evidence = {"requirement_ids": requirements_for(item_id)}
    else:
        value = bool(connections_for(item_id))
        evidence = {"connections": connections_for(item_id)}
    return {"status": "ok", "item_id": item_id, "condition": condition, "value": value, "evidence": evidence}


def validate_operation_candidate(
    operation: str,
    element_id: str | None = None,
    element_name: str | None = None,
    element_type: str | None = None,
    source_id: str | None = None,
    target_id: str | None = None,
    relationship_type: str | None = None,
    requirement_id: str | None = None,
) -> dict:
    raw = {
        "operation": operation,
        "element_id": element_id,
        "element_name": element_name,
        "element_type": element_type,
        "source_id": source_id,
        "target_id": target_id,
        "relationship_type": relationship_type,
        "requirement_id": requirement_id,
    }
    candidate = {key: value for key, value in raw.items() if value is not None}
    result = validate_candidate(candidate)
    # A structurally valid proposal or passing validation is a successful tool observation, not an applied model change.
    return {"status": "rejected" if result["engineering_result"] == "REJECTED" else "ok", **result}


TOOL_SCHEMAS = [
    {
        "type": "function", "name": "list_available_items",
        "description": "List elements present in the local EV demonstration model. Use category 'power' or 'control', or omit category to list all.",
        "parameters": {"type": "object", "properties": {"category": {"type": "string", "description": "Optional category: power or control."}}, "required": []},
    },
    {
        "type": "function", "name": "get_metadata",
        "description": "Get exact metadata and linked requirement details for an EV model element ID, such as BAT-001, MCU-001, or MOT-001.",
        "parameters": {"type": "object", "properties": {"item_id": {"type": "string"}}, "required": ["item_id"]},
    },
    {
        "type": "function", "name": "check_condition",
        "description": "Check whether an element exists, has_requirement, or has_connection. Only use these exact condition values.",
        "parameters": {"type": "object", "properties": {"item_id": {"type": "string"}, "condition": {"type": "string", "enum": sorted(SUPPORTED_CONDITIONS)}}, "required": ["item_id", "condition"]},
    },
    {
        "type": "function", "name": "validate_operation_candidate",
        "description": "Validate a proposed SysML operation locally. This NEVER applies a model change and is NOT official SysML validation.",
        "parameters": {
            "type": "object",
            "properties": {
                "operation": {"type": "string", "enum": ["add_component", "connect_components", "satisfy_requirement"]},
                "element_id": {"type": "string"}, "element_name": {"type": "string"},
                "element_type": {"type": "string", "enum": sorted({"Battery", "MotorController", "ElectricMotor", "ChargingSystem", "ThermalManagementSystem", "VehicleControlUnit"})},
                "source_id": {"type": "string"},
                "target_id": {"type": "string"}, "relationship_type": {"type": "string", "enum": sorted({"PowerConnection", "SignalConnection", "ThermalConnection"})},
                "requirement_id": {"type": "string"},
            },
            "required": ["operation"],
        },
    },
]

TOOL_FUNCTIONS = {
    "list_available_items": list_available_items,
    "get_metadata": get_metadata,
    "check_condition": check_condition,
    "validate_operation_candidate": validate_operation_candidate,
}

EXPECTED_ARGUMENTS = {
    "list_available_items": {"category"},
    "get_metadata": {"item_id"},
    "check_condition": {"item_id", "condition"},
    "validate_operation_candidate": {"operation", "element_id", "element_name", "element_type", "source_id", "target_id", "relationship_type", "requirement_id"},
}
REQUIRED_ARGUMENTS = {
    "list_available_items": set(),
    "get_metadata": {"item_id"},
    "check_condition": {"item_id", "condition"},
    "validate_operation_candidate": {"operation"},
}


def execute_tool(name: str, arguments: Any) -> dict:
    if not isinstance(name, str) or name not in TOOL_FUNCTIONS:
        return {"status": "rejected", "error": f"Unknown tool '{name}'. No tool was executed."}
    if not isinstance(arguments, dict):
        return {"status": "rejected", "error": "Tool arguments must be a JSON object."}
    unexpected = set(arguments) - EXPECTED_ARGUMENTS[name]
    missing = REQUIRED_ARGUMENTS[name] - set(arguments)
    if unexpected or missing:
        return {"status": "rejected", "error": f"Invalid arguments. Missing={sorted(missing)}, unexpected={sorted(unexpected)}."}
    try:
        return TOOL_FUNCTIONS[name](**arguments)
    except ToolError as exc:
        return {"status": "rejected", "error": str(exc)}
    except Exception as exc:
        return {"status": "tool_error", "error": f"Tool execution failed safely: {type(exc).__name__}."}
