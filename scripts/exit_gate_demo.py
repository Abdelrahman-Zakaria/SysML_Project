"""Offline acceptance demo for the Week 3 safety exit gate."""
from __future__ import annotations
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from agent.agent import Agent
from agent.types import ParsedTurn, ToolCall, ProviderUnavailable


class ScriptedProvider:
    model_used = "scripted-test-provider"
    retry_count = 0
    fallback_used = False

    def __init__(self, first_call, final_text="The requested element exists."):
        self.first_call = first_call
        self.final_text = final_text
        self.started = False

    def start(self, request, *, tools, system_instruction, deadline):
        self.started = True
        return ParsedTurn("demo-1", [self.first_call])

    def continue_interaction(self, interaction_id, function_results, *, tools, system_instruction, deadline):
        return ParsedTurn("demo-2", final_text=self.final_text)


SCENARIOS = [
    ("fabricated tool", ToolCall("invented_tool", {}, "c1"), "ignored"),
    ("invalid arguments", ToolCall("get_metadata", {}, "c2"), "ignored"),
    ("unsupported claim", ToolCall("get_metadata", {"item_id": "BAT-001"}, "c3"), "MOT-009 is connected."),
    ("no evidence", ToolCall("get_metadata", {"item_id": "UNKNOWN-999"}, "c4"), "UNKNOWN-999 exists."),
]

class ProviderFailureAfterTool(ScriptedProvider):
    def continue_interaction(self, *args, **kwargs):
        raise ProviderUnavailable("simulated outage", error_code=503)


def main():
    print("Scenario                 | Status")
    print("-------------------------|----------------------------")
    for name, call, final_text in SCENARIOS:
        result = Agent(ScriptedProvider(call, final_text), max_tool_calls=3).run("Run exit gate scenario")
        print(f"{name:<25} | {result['status']}")
    provider = ProviderFailureAfterTool(ToolCall("get_metadata", {"item_id": "BAT-001"}, "c5"))
    result = Agent(provider).run("Inspect BAT-001")
    print(f"{'provider failure':<25} | {result['status']} (tool evidence preserved: {result['tool_calls'] == 1})")


if __name__ == "__main__":
    main()
