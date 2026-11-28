"""Bounded control loop used by the Gemini-powered application and isolated unit tests."""
from __future__ import annotations
from typing import Any
from time import monotonic
import json
import re

from .tools import TOOL_SCHEMAS, execute_tool
from .types import ParsedTurn, ToolCall, ProviderUnavailable, TimeBudgetExceeded
from .prompts import SYSTEM_INSTRUCTION

ID_PATTERN = re.compile(r"\b[A-Z]{2,5}-\d{3}\b")


class Agent:
    def __init__(self, provider, max_tool_calls: int = 3, max_seconds: float = 120.0):
        if max_tool_calls < 1:
            raise ValueError("max_tool_calls must be >= 1")
        if max_seconds <= 0:
            raise ValueError("max_seconds must be > 0")
        self.provider = provider
        self.max_tool_calls = max_tool_calls
        self.max_seconds = max_seconds

    def run(self, user_request: str) -> dict:
        if not isinstance(user_request, str) or not user_request.strip():
            return self._base_result("rejected", "Please provide a non-empty request.")
        observations: list[dict] = []
        started = monotonic()
        deadline = started + self.max_seconds
        consecutive_bad_calls = 0
        function_results: list[dict] = []
        try:
            turn = self.provider.start(
                user_request, tools=TOOL_SCHEMAS,
                system_instruction=SYSTEM_INSTRUCTION, deadline=deadline,
            )
            while True:
                if monotonic() >= deadline:
                    return self._result("time_budget_exceeded", "Stopped safely: time budget exceeded.", observations, started)
                if turn.tool_calls:
                    remaining = self.max_tool_calls - len(observations)
                    if remaining <= 0:
                        return self._result("call_limit_reached", "Stopped safely: maximum tool-call limit reached.", observations, started)
                    function_results = []
                    for call in turn.tool_calls:
                        if len(observations) >= self.max_tool_calls:
                            result = {"status": "rejected", "error": "call_limit_reached: this proposed call was not executed."}
                            function_results.append(self._function_result(call, result))
                            continue
                        result = execute_tool(call.name, call.arguments)
                        observation = {"tool": call.name, "arguments": call.arguments, **result}
                        observations.append(observation)
                        function_results.append(self._function_result(call, result))
                        if result.get("status") in {"rejected", "tool_error"}:
                            consecutive_bad_calls += 1
                        else:
                            consecutive_bad_calls = 0
                        # One rejected/error observation is returned to the model for one correction.
                        # Two consecutive bad observations stop the run before the call budget is wasted.
                        if consecutive_bad_calls >= 2:
                            return self._result(
                                "failed_safely",
                                "Stopped safely after two consecutive rejected tool calls or tool errors. No engineering result is confirmed.",
                                observations, started,
                            )
                    tools_for_next_turn = TOOL_SCHEMAS if len(observations) < self.max_tool_calls else []
                    turn = self.provider.continue_interaction(
                        turn.interaction_id, function_results,
                        tools=tools_for_next_turn,
                        system_instruction=SYSTEM_INSTRUCTION,
                        deadline=deadline,
                    )
                    continue
                if not isinstance(turn.final_text, str) or not turn.final_text.strip():
                    return self._result("failed_safely", "The model returned neither a tool call nor a final answer.", observations, started)
                return self._finalize(turn.final_text, observations, started)
        except TimeBudgetExceeded:
            return self._result("time_budget_exceeded", "Stopped safely: time budget exceeded.", observations, started)
        except ProviderUnavailable as exc:
            result = self._result(
                "provider_unavailable",
                "Gemini is temporarily unavailable. Only the deterministic local tool facts below are retained; no model summary is confirmed.",
                observations, started,
            )
            result.update({
                "last_error_code": exc.error_code,
                "model_used": getattr(self.provider, "model_used", None),
                "retries": getattr(self.provider, "retry_count", 0),
                "fallback_used": getattr(self.provider, "fallback_used", False),
            })
            return result
        except Exception as exc:
            result = self._result("failed_safely", f"Agent failed safely ({type(exc).__name__}). No engineering result is confirmed.", observations, started)
            return result

    @staticmethod
    def _function_result(call: ToolCall, result: dict) -> dict:
        return {"type": "function_result", "name": call.name, "call_id": call.call_id, "result": result}

    def _finalize(self, model_text: str, observations: list[dict], started: float) -> dict:
        successful = [item for item in observations if item.get("status") == "ok"]
        unsuccessful = [item for item in observations if item.get("status") != "ok"]
        verified_text = json.dumps(successful, ensure_ascii=False, indent=2)
        mentioned_ids = set(ID_PATTERN.findall(model_text.upper()))
        evidence_ids = set(ID_PATTERN.findall(json.dumps(successful, ensure_ascii=False).upper()))
        unsupported_ids = sorted(mentioned_ids - evidence_ids)

        if observations and not successful:
            if any(item.get("status") in {"rejected", "tool_error"} for item in observations):
                return self._result(
                    "failed_safely",
                    "The tool request was rejected or failed. No engineering result is confirmed.",
                    observations, started,
                )
            return self._result(
                "no_evidence",
                "I could not verify the request from the local demonstration model. No engineering result is confirmed.",
                observations, started,
            )
        if unsupported_ids:
            result = self._result(
                "unsupported_claim_detected",
                "The model mentioned IDs that were not confirmed by successful tool results: " + ", ".join(unsupported_ids) + ".\nVerified tool facts:\n" + verified_text,
                observations, started,
            )
            result["unsupported_ids"] = unsupported_ids
            result["verified_facts"] = successful
            result["model_explanation"] = {"trust": "unverified", "text": model_text}
            return result
        if successful and unsuccessful:
            unverified = sorted({str(item.get("item_id") or item.get("arguments", {}).get("item_id") or item.get("tool")) for item in unsuccessful})
            result = self._result(
                "partial_evidence",
                "Some requested information was verified, but some results remain unverified: " + ", ".join(unverified) + ".",
                observations, started,
            )
            result["unverified_items"] = unverified
            result["verified_facts"] = successful
            result["model_explanation"] = {"trust": "unverified", "text": model_text}
            return result
        result = self._result(
            "response_with_observations" if observations else "answered_without_tools",
            model_text, observations, started,
        )
        result["verified_facts"] = successful
        result["model_explanation"] = {"trust": "unverified", "text": model_text}
        return result

    def _base_result(self, status: str, answer: str) -> dict:
        return {"status": status, "answer": answer, "tool_calls": 0, "observations": [], "verified_facts": [], "engineering_result": "NOT_CONFIRMED"}

    def _result(self, status: str, answer: str, observations: list[dict], started: float) -> dict:
        return {
            "status": status,
            "answer": answer,
            "tool_calls": len(observations),
            "observations": observations,
            "verified_facts": [item for item in observations if item.get("status") == "ok"],
            "engineering_result": "NOT_CONFIRMED",
            "elapsed_seconds": round(monotonic() - started, 3),
            "model_used": getattr(self.provider, "model_used", None),
            "retries": getattr(self.provider, "retry_count", 0),
            "fallback_used": getattr(self.provider, "fallback_used", False),
        }
