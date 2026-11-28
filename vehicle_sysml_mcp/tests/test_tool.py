
from sysml_parser import (
    get_sysml_model_summary,
    MODEL_FILES
)


def test_tool_does_not_modify_model():
    model_path = MODEL_FILES["VehicleSystem"]

    original_content = model_path.read_bytes()

    result = get_sysml_model_summary("VehicleSystem")

    content_after_call = model_path.read_bytes()

    assert result["status"] == "success"
    assert content_after_call == original_content
