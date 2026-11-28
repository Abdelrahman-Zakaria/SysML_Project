from agent.sysml import validate_candidate, inspect_model


def test_valid_connection_is_only_a_proposal():
    result = validate_candidate({"operation": "connect_components", "source_id": " bat-001 ", "target_id": "mot-001", "relationship_type": "PowerConnection"})
    assert result["engineering_result"] == "PROPOSAL_ONLY"
    assert result["official_validation"] == "unavailable"


def test_unknown_endpoint_rejected():
    result = validate_candidate({"operation": "connect_components", "source_id": "BAT-001", "target_id": "MISSING", "relationship_type": "PowerConnection"})
    assert result["engineering_result"] == "REJECTED"


def test_unknown_operation_rejected():
    assert validate_candidate({"operation": "delete_everything"})["engineering_result"] == "REJECTED"


def test_bogus_relationship_rejected():
    result = validate_candidate({"operation": "connect_components", "source_id": "BAT-001", "target_id": "MOT-001", "relationship_type": "Bogus"})
    assert result["engineering_result"] == "REJECTED"


def test_unknown_element_type_rejected():
    result = validate_candidate({"operation": "add_component", "element_id": "THM-001", "element_name": "Thermal", "element_type": "BogusType"})
    assert result["engineering_result"] == "REJECTED"


def test_candidate_does_not_mutate_global_model():
    before = inspect_model()
    validate_candidate({"operation": "add_component", "element_id": "THM-001", "element_name": "Thermal Management System", "element_type": "ThermalManagementSystem"})
    after = inspect_model()
    assert before == after


def test_satisfy_requirement_candidate():
    result = validate_candidate({"operation": "satisfy_requirement", "requirement_id": "req-001", "element_id": "bat-001"})
    assert result["engineering_result"] == "PROPOSAL_ONLY"
