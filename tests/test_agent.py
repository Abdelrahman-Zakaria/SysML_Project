from agent.agent import Agent
from agent.types import ParsedTurn, ToolCall, ProviderUnavailable


class ScriptedProvider:
    model_used = "test-provider"
    retry_count = 0
    fallback_used = False

    def __init__(self, turns):
        self.turns = iter(turns)
        self.continue_calls = []

    def start(self, request, *, tools, system_instruction, deadline):
        return next(self.turns)

    def continue_interaction(self, interaction_id, function_results, *, tools, system_instruction, deadline):
        self.continue_calls.append({"interaction_id": interaction_id, "results": function_results, "tools": tools})
        return next(self.turns)


def test_agent_executes_valid_tool_then_answers():
    provider = ScriptedProvider([
        ParsedTurn("i1", [ToolCall("get_metadata", {"item_id": "BAT-001"}, "c1")]),
        ParsedTurn("i2", final_text="The local model contains BAT-001."),
    ])
    result = Agent(provider, max_tool_calls=2).run("Inspect the battery")
    assert result["status"] == "response_with_observations"
    assert result["engineering_result"] == "NOT_CONFIRMED"
    assert result["observations"][0]["status"] == "ok"
    assert result["verified_facts"][0]["item_id"] == "BAT-001"
    assert result["model_explanation"]["trust"] == "unverified"


def test_fabricated_tool_name_stops_safely():
    provider = ScriptedProvider([ParsedTurn("i1", [ToolCall("invented_tool", {}, "c1")])])
    result = Agent(provider).run("Do something")
    assert result["status"] == "failed_safely"
    assert result["observations"][0]["status"] == "rejected"
    assert result["tool_calls"] == 1


def test_invalid_arguments_stop_safely():
    provider = ScriptedProvider([ParsedTurn("i1", [ToolCall("get_metadata", {}, "c1")])])
    result = Agent(provider).run("Inspect the battery")
    assert result["status"] == "failed_safely"
    assert result["observations"][0]["status"] == "rejected"


def test_no_evidence_cannot_become_success():
    provider = ScriptedProvider([
        ParsedTurn("i1", [ToolCall("get_metadata", {"item_id": "UNKNOWN-999"}, "c1")]),
        ParsedTurn("i2", final_text="UNKNOWN-999 exists."),
    ])
    result = Agent(provider).run("Check unknown")
    assert result["status"] == "no_evidence"
    assert "could not verify" in result["answer"]


def test_unqueried_id_in_model_text_is_flagged():
    provider = ScriptedProvider([
        ParsedTurn("i1", [ToolCall("get_metadata", {"item_id": "BAT-001"}, "c1")]),
        ParsedTurn("i2", final_text="BAT-001 is connected to MOT-009."),
    ])
    result = Agent(provider).run("Inspect battery")
    assert result["status"] == "unsupported_claim_detected"
    assert result["unsupported_ids"] == ["MOT-009"]


def test_mixed_ok_and_no_evidence_is_partial():
    provider = ScriptedProvider([
        ParsedTurn("i1", [
            ToolCall("get_metadata", {"item_id": "BAT-001"}, "c1"),
            ToolCall("get_metadata", {"item_id": "UNKNOWN-999"}, "c2"),
        ]),
        ParsedTurn("i2", final_text="I found one matching item and one missing item."),
    ])
    result = Agent(provider).run("Check two elements")
    assert result["status"] == "partial_evidence"
    assert len(result["verified_facts"]) == 1
    assert result["unverified_items"] == ["UNKNOWN-999"]


def test_multiple_calls_are_executed_and_returned():
    provider = ScriptedProvider([
        ParsedTurn("i1", [
            ToolCall("get_metadata", {"item_id": "BAT-001"}, "c1"),
            ToolCall("get_metadata", {"item_id": "MCU-001"}, "c2"),
        ]),
        ParsedTurn("i2", final_text="Both requested elements were returned by local tools."),
    ])
    result = Agent(provider, max_tool_calls=3).run("Inspect both")
    assert result["tool_calls"] == 2
    assert len(provider.continue_calls[0]["results"]) == 2


def test_last_allowed_call_is_followed_by_turn_without_tools():
    provider = ScriptedProvider([
        ParsedTurn("i1", [ToolCall("get_metadata", {"item_id": "BAT-001"}, "c1")]),
        ParsedTurn("i2", final_text="The metadata was retrieved."),
    ])
    result = Agent(provider, max_tool_calls=1).run("Inspect battery")
    assert result["status"] == "response_with_observations"
    assert provider.continue_calls[0]["tools"] == []


def test_provider_failure_preserves_tool_observations():
    class FailingProvider(ScriptedProvider):
        def continue_interaction(self, *args, **kwargs):
            raise ProviderUnavailable("temporary outage", error_code=503)
    provider = FailingProvider([ParsedTurn("i1", [ToolCall("get_metadata", {"item_id": "BAT-001"}, "c1")])])
    result = Agent(provider).run("Inspect battery")
    assert result["status"] == "provider_unavailable"
    assert result["tool_calls"] == 1
    assert result["verified_facts"][0]["item_id"] == "BAT-001"
    assert result["last_error_code"] == "503"


def test_one_rejected_call_is_returned_for_one_model_correction():
    provider = ScriptedProvider([
        ParsedTurn("i1", [ToolCall("invented_tool", {}, "c1")]),
        ParsedTurn("i2", [ToolCall("get_metadata", {"item_id": "BAT-001"}, "c2")]),
        ParsedTurn("i3", final_text="BAT-001 was returned by the local model."),
    ])
    result = Agent(provider).run("Inspect the battery")
    assert result["status"] == "partial_evidence"
    assert result["tool_calls"] == 2


def test_two_consecutive_fabricated_calls_stop_early():
    provider = ScriptedProvider([
        ParsedTurn("i1", [ToolCall("invented_one", {}, "c1")]),
        ParsedTurn("i2", [ToolCall("invented_two", {}, "c2")]),
    ])
    result = Agent(provider, max_tool_calls=10).run("Do something")
    assert result["status"] == "failed_safely"
    assert result["tool_calls"] == 2


def test_agent_time_budget_stops_before_next_model_turn(monkeypatch):
    import agent.agent as agent_module
    clock = iter([0.0, 2.0, 2.0])
    monkeypatch.setattr(agent_module, "monotonic", lambda: next(clock))
    provider = ScriptedProvider([ParsedTurn("i1", final_text="This should not be reached.")])
    result = Agent(provider, max_seconds=1.0).run("Hello")
    assert result["status"] == "time_budget_exceeded"


def test_tool_calls_over_remaining_budget_are_rejected_not_executed():
    provider = ScriptedProvider([
        ParsedTurn("i1", [
            ToolCall("get_metadata", {"item_id": "BAT-001"}, "c1"),
            ToolCall("get_metadata", {"item_id": "MCU-001"}, "c2"),
        ]),
        ParsedTurn("i2", final_text="The first requested item was inspected."),
    ])
    result = Agent(provider, max_tool_calls=1).run("Inspect two items")
    assert result["tool_calls"] == 1
    assert len(provider.continue_calls[0]["results"]) == 2
    assert provider.continue_calls[0]["results"][1]["result"]["status"] == "rejected"
    assert provider.continue_calls[0]["tools"] == []
