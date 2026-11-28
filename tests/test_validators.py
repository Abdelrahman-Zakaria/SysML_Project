from agent.validators import ValidationResult, run_validator, UnavailableValidatorBackend, OmgPilotValidator, render_sysml_text
from agent.sysml import inspect_model


class PassingBackend:
    name = "fake_pass"
    def validate(self, text):
        assert "package EVModel" in text
        return ValidationResult("passed", self.name, ["ok"])


class FailingBackend:
    name = "fake_fail"
    def validate(self, text):
        return ValidationResult("failed", self.name, ["syntax error"])


class CrashingBackend:
    name = "fake_crash"
    def validate(self, text):
        raise RuntimeError("crashed")


def test_render_sysml_preview():
    text = render_sysml_text(inspect_model())
    assert "part def Battery;" in text
    assert "connect high_voltage_Battery to motor_Controller;" in text
    assert "requirement def" in text


def test_fake_validator_pass_can_validate():
    result = run_validator(PassingBackend(), "package EVModel {}")
    assert result.status == "passed"


def test_fake_validator_fail_is_rejected_by_sysml_flow():
    from agent.sysml import validate_candidate
    result = validate_candidate({"operation": "connect_components", "source_id": "BAT-001", "target_id": "MOT-001", "relationship_type": "PowerConnection"}, backend=FailingBackend())
    assert result["official_validation"] == "failed"
    assert result["engineering_result"] == "REJECTED"


def test_validator_crash_never_becomes_success():
    from agent.sysml import validate_candidate
    result = validate_candidate({"operation": "connect_components", "source_id": "BAT-001", "target_id": "MOT-001", "relationship_type": "PowerConnection"}, backend=CrashingBackend())
    assert result["official_validation"] == "error"
    assert result["engineering_result"] == "PROPOSAL_ONLY"


def test_missing_validator_is_unavailable():
    result = OmgPilotValidator(command="/definitely/not/a/real/validator").validate("package EVModel {}")
    assert result.status == "unavailable"


def test_no_backend_configured_is_unavailable():
    assert UnavailableValidatorBackend().validate("text").status == "unavailable"


def test_passing_backend_is_the_only_path_to_validated_result():
    from agent.sysml import validate_candidate
    result = validate_candidate({"operation": "connect_components", "source_id": "BAT-001", "target_id": "MOT-001", "relationship_type": "PowerConnection"}, backend=PassingBackend())
    assert result["official_validation"] == "passed"
    assert result["engineering_result"] == "VALIDATED_BY_FAKE_PASS"
