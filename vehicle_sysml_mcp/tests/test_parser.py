
import pytest

from sysml_parser import (
    parse_sysml_model,
    get_sysml_model_summary,
    MODEL_FILES
)


def test_parse_parts():
    source = """
    part def Car;
    part def Motor;
    """

    result = parse_sysml_model(source)

    assert result["parts"] == ["Car", "Motor"]


def test_parse_attributes():
    source = """
    attribute MaxSpeed : Real;
    attribute voltage : Real;
    """

    result = parse_sysml_model(source)

    assert result["attributes"] == ["MaxSpeed", "voltage"]


def test_parse_ports():
    source = """
    port Supply_IN;
    port supply_out;
    """

    result = parse_sysml_model(source)

    assert result["ports"] == ["Supply_IN", "supply_out"]


def test_parse_connections_and_actions():
    source = """
    connection BatteryToMotor;
    action def StartCar;
    """

    result = parse_sysml_model(source)

    assert result["connections"] == ["BatteryToMotor"]
    assert result["actions"] == ["StartCar"]


def test_unknown_model():
    with pytest.raises(ValueError):
        get_sysml_model_summary("UnknownModel")


def test_missing_model_file(monkeypatch, tmp_path):
    missing_file = tmp_path / "missing.sysml"

    monkeypatch.setitem(
        MODEL_FILES,
        "VehicleSystem",
        missing_file
    )

    with pytest.raises(FileNotFoundError):
        get_sysml_model_summary("VehicleSystem")


def test_empty_model_file(monkeypatch, tmp_path):
    empty_file = tmp_path / "empty.sysml"
    empty_file.write_text("", encoding="utf-8")

    monkeypatch.setitem(
        MODEL_FILES,
        "VehicleSystem",
        empty_file
    )

    with pytest.raises(ValueError, match="empty"):
        get_sysml_model_summary("VehicleSystem")


def test_real_vehicle_model():
    result = get_sysml_model_summary("VehicleSystem")

    assert result["model_name"] == "VehicleSystem"
    assert result["status"] == "success"
    assert result["parts_count"] == 5
    assert result["actions_count"] == 2
