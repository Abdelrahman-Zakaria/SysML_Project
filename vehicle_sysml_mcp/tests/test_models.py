
import pytest
from pydantic import ValidationError

from models import ModelRequest, ModelSummary


def test_valid_model_request():
    request = ModelRequest(model_name="VehicleSystem")

    assert request.model_name == "VehicleSystem"


def test_invalid_model_name():
    with pytest.raises(ValidationError):
        ModelRequest(model_name="CarSystem")


def test_extra_input_is_rejected():
    with pytest.raises(ValidationError):
        ModelRequest(
            model_name="VehicleSystem",
            file_path="C:/private/model.sysml"
        )


def test_valid_summary():
    summary = ModelSummary(
        model_name="VehicleSystem",
        status="success",
        parts=["Car", "Motor"],
        attributes=["MaxSpeed"],
        ports=["Supply_IN"],
        connections=["BatteryToMotor"],
        actions=["StartCar"],
        parts_count=2,
        attributes_count=1,
        ports_count=1,
        connections_count=1,
        actions_count=1
    )

    assert summary.parts_count == 2
