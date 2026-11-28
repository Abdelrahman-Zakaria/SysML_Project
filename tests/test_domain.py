
import pytest
from pydantic import ValidationError

from domain import get_model_requirements
from schemas import Requirement


def test_get_existing_model():
    result = get_model_requirements("EV-001")

    assert result["model_id"] == "EV-001"
    assert len(result["requirements"]) == 2


def test_get_non_existing_model():
    result = get_model_requirements("EV-999")

    assert "error" in result
    assert "not found" in result["error"]


def test_empty_model_id():
    result = get_model_requirements("")

    assert result["error"] == "Invalid model_id"


def test_whitespace_model_id():
    result = get_model_requirements("   ")

    assert result["error"] == "Invalid model_id"


def test_requirement_validation():
    with pytest.raises(ValidationError):
        Requirement(
            id="REQ-001",
            name="Fast Charging"
            # description is missing
        )
