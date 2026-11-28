"""Single source of truth for the small, fabricated EV demonstration model.

These records are educational demo data, not a real vehicle engineering model.
"""
from __future__ import annotations

MODEL_ID = "EV-MODEL-001"

ELEMENTS = {
    "BAT-001": {
        "name": "High-voltage Battery",
        "category": "power",
        "type": "PartDefinition",
        "element_type": "Battery",
        "kind": "part",
        "description": "Stores electrical energy for the EV powertrain.",
    },
    "MCU-001": {
        "name": "Motor Controller",
        "category": "control",
        "type": "PartDefinition",
        "element_type": "MotorController",
        "kind": "part",
        "description": "Controls electrical power delivered to the motor.",
    },
    "MOT-001": {
        "name": "Electric Motor",
        "category": "power",
        "type": "PartDefinition",
        "element_type": "ElectricMotor",
        "kind": "part",
        "description": "Converts electrical energy into mechanical motion.",
    },
}

REQUIREMENTS = {
    "REQ-001": {
        "text": "The battery shall store electrical energy for the powertrain.",
        "satisfied_by": ["BAT-001"],
        "status": "open",
    },
    "REQ-002": {
        "text": "The motor controller shall control power delivered to the motor.",
        "satisfied_by": ["MCU-001"],
        "status": "open",
    },
}

CONNECTIONS = [
    {"source": "BAT-001", "target": "MCU-001", "kind": "PowerConnection"},
    {"source": "MCU-001", "target": "MOT-001", "kind": "PowerConnection"},
]

ALLOWED_RELATIONSHIPS = {
    "PowerConnection",
    "SignalConnection",
    "ThermalConnection",
}
ALLOWED_ELEMENT_TYPES = {
    "Battery",
    "MotorController",
    "ElectricMotor",
    "ChargingSystem",
    "ThermalManagementSystem",
    "VehicleControlUnit",
}


def normalize_id(value: str) -> str:
    return value.strip().upper()


def connections_for(element_id: str) -> list[str]:
    element_id = normalize_id(element_id)
    linked: list[str] = []
    for connection in CONNECTIONS:
        if connection["source"] == element_id:
            linked.append(connection["target"])
        elif connection["target"] == element_id:
            linked.append(connection["source"])
    return linked


def requirements_for(element_id: str) -> list[str]:
    element_id = normalize_id(element_id)
    return [
        requirement_id
        for requirement_id, data in REQUIREMENTS.items()
        if element_id in data["satisfied_by"]
    ]


def build_model_snapshot() -> dict:
    return {
        "model_id": MODEL_ID,
        "elements": {
            element_id: {
                "name": data["name"],
                "kind": data["kind"],
                "type": data["element_type"],
            }
            for element_id, data in ELEMENTS.items()
        },
        "connections": [dict(connection) for connection in CONNECTIONS],
        "requirements": {key: dict(value) for key, value in REQUIREMENTS.items()},
    }
