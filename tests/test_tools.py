from agent.tools import execute_tool, list_available_items, get_metadata, check_condition


def test_list_items_success():
    result = list_available_items()
    assert result["status"] == "ok"
    assert result["count"] == 3


def test_metadata_success_and_requirement_text():
    result = get_metadata(" mcu-001 ")
    assert result["status"] == "ok"
    assert result["name"] == "Motor Controller"
    assert result["requirement_details"][0]["id"] == "REQ-002"
    assert result["requirement_details"][0]["text"]


def test_unknown_item_returns_no_evidence():
    assert get_metadata("UNKNOWN-999")["status"] == "no_evidence"


def test_unknown_tool_rejected():
    assert execute_tool("delete_model", {})["status"] == "rejected"


def test_invalid_arguments_rejected():
    assert execute_tool("get_metadata", {"item_id": 123})["status"] == "rejected"


def test_extra_arguments_rejected():
    assert execute_tool("get_metadata", {"item_id": "BAT-001", "force": True})["status"] == "rejected"


def test_unsupported_condition_rejected():
    assert execute_tool("check_condition", {"item_id": "BAT-001", "condition": "is_perfect"})["status"] == "rejected"


def test_connection_condition_success():
    result = check_condition("MCU-001", "has_connection")
    assert result["status"] == "ok" and result["value"] is True


def test_unexpected_tool_failure_fails_closed(monkeypatch):
    from agent import tools
    def broken_tool(**kwargs):
        raise RuntimeError("simulated database failure")
    monkeypatch.setitem(tools.TOOL_FUNCTIONS, "get_metadata", broken_tool)
    result = tools.execute_tool("get_metadata", {"item_id": "BAT-001"})
    assert result["status"] == "tool_error"


def test_sysml_candidate_tool_only_proposes():
    result = execute_tool("validate_operation_candidate", {
        "operation": "add_component", "element_id": "THM-001",
        "element_name": "Thermal Management System", "element_type": "ThermalManagementSystem",
    })
    assert result["status"] == "ok"
    assert result["engineering_result"] == "PROPOSAL_ONLY"


def test_sysml_candidate_tool_passes_with_passing_validator():
    from agent.validators import ValidationResult
    import agent.sysml as sysml_module
    class PassingBackend:
        name = "compiler_cli"
        def validate(self, text):
            return ValidationResult("passed", self.name, ["OK"])
    original_backend = sysml_module.default_validator_backend
    sysml_module.default_validator_backend = lambda: PassingBackend()
    try:
        result = execute_tool("validate_operation_candidate", {
            "operation": "connect_components", "source_id": "BAT-001",
            "target_id": "MOT-001", "relationship_type": "PowerConnection",
        })
        assert result["status"] == "ok"
        assert result["engineering_result"] == "VALIDATED_BY_COMPILER_CLI"
        assert result["official_validation"] == "passed"
    finally:
        sysml_module.default_validator_backend = original_backend


def test_sysml_candidate_tool_rejected_when_invalid():
    result = execute_tool("validate_operation_candidate", {
        "operation": "connect_components", "source_id": "BAT-001",
        "target_id": "UNKNOWN-999", "relationship_type": "PowerConnection",
    })
    assert result["status"] == "rejected"
    assert result["engineering_result"] == "REJECTED"
