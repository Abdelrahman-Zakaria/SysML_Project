from types import SimpleNamespace
import pytest

from agent.agent import Agent
from agent.gemini_adapter import GeminiProvider, SYSTEM_INSTRUCTION, parse_interaction
from agent.types import ProviderUnavailable


class APIError(Exception):
    def __init__(self, code):
        super().__init__(f"HTTP {code}")
        self.code = code


def interaction(*, interaction_id="i1", calls=None, text=""):
    steps = []
    for index, (name, args, call_id) in enumerate(calls or []):
        steps.append(SimpleNamespace(type="function_call", name=name, arguments=args, id=call_id))
    return SimpleNamespace(id=interaction_id, steps=steps, output_text=text)


class FakeInteractions:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        response = self.responses.pop(0)
        if isinstance(response, Exception):
            raise response
        return response


class FakeClient:
    def __init__(self, responses):
        self.interactions = FakeInteractions(responses)


def test_parse_interaction_isolates_sdk_shape():
    parsed = parse_interaction(interaction(calls=[("get_metadata", {"item_id": "BAT-001"}, "c1")]))
    assert parsed.tool_calls[0].name == "get_metadata"
    assert parsed.tool_calls[0].arguments == {"item_id": "BAT-001"}


def test_tool_call_then_final_text_and_system_instruction_each_turn():
    client = FakeClient([
        interaction(calls=[("get_metadata", {"item_id": "BAT-001"}, "c1")]),
        interaction(interaction_id="i2", text="The local model returned BAT-001."),
    ])
    provider = GeminiProvider(model="gemini-3.6-flash", fallback_models=[], client=client, sleep_fn=lambda _: None)
    result = Agent(provider).run("Get metadata for BAT-001")
    assert result["status"] == "response_with_observations"
    assert len(client.interactions.calls) == 2
    assert all(call["system_instruction"] == SYSTEM_INSTRUCTION for call in client.interactions.calls)


def test_last_allowed_call_sends_empty_tools():
    client = FakeClient([
        interaction(calls=[("get_metadata", {"item_id": "BAT-001"}, "c1")]),
        interaction(interaction_id="i2", text="Done."),
    ])
    provider = GeminiProvider(model="gemini-3.6-flash", fallback_models=[], client=client, sleep_fn=lambda _: None)
    result = Agent(provider, max_tool_calls=1).run("Inspect BAT-001")
    assert result["status"] == "response_with_observations"
    assert client.interactions.calls[1]["tools"] == []


def test_multiple_function_calls_are_handled():
    client = FakeClient([
        interaction(calls=[
            ("get_metadata", {"item_id": "BAT-001"}, "c1"),
            ("get_metadata", {"item_id": "MCU-001"}, "c2"),
        ]),
        interaction(interaction_id="i2", text="Two local elements were inspected."),
    ])
    provider = GeminiProvider(model="gemini-3.6-flash", fallback_models=[], client=client, sleep_fn=lambda _: None)
    result = Agent(provider, max_tool_calls=3).run("Inspect both elements")
    assert result["tool_calls"] == 2
    assert len(client.interactions.calls[1]["input"]) == 2


def test_503_twice_then_success_retries_two_times():
    client = FakeClient([APIError(503), APIError(503), interaction(text="Recovered.")])
    provider = GeminiProvider(model="gemini-3.6-flash", fallback_models=[], client=client, sleep_fn=lambda _: None)
    turn = provider.start("Hello", tools=[], system_instruction=SYSTEM_INSTRUCTION, deadline=10**12)
    assert turn.final_text == "Recovered."
    assert provider.retry_count == 2
    assert len(client.interactions.calls) == 3


@pytest.mark.parametrize("code", [400, 401])
def test_non_retryable_errors_fail_once(code):
    client = FakeClient([APIError(code), interaction(text="should not be reached")])
    provider = GeminiProvider(model="gemini-3.6-flash", fallback_models=[], client=client, sleep_fn=lambda _: None)
    with pytest.raises(ProviderUnavailable):
        provider.start("Hello", tools=[], system_instruction=SYSTEM_INSTRUCTION, deadline=10**12)
    assert len(client.interactions.calls) == 1
    assert provider.retry_count == 0


def test_404_falls_back_to_next_model():
    client = FakeClient([APIError(404), interaction(text="Fallback worked.")])
    provider = GeminiProvider(model="missing-model", fallback_models=["gemini-3.5-flash-lite"], client=client, sleep_fn=lambda _: None)
    turn = provider.start("Hello", tools=[], system_instruction=SYSTEM_INSTRUCTION, deadline=10**12)
    assert turn.final_text == "Fallback worked."
    assert provider.model_used == "gemini-3.5-flash-lite"
    assert provider.fallback_used is True
    assert len(client.interactions.calls) == 2


def test_503_forever_returns_provider_unavailable_after_three_attempts():
    client = FakeClient([APIError(503), APIError(503), APIError(503)])
    provider = GeminiProvider(model="gemini-3.6-flash", fallback_models=[], client=client, sleep_fn=lambda _: None)
    with pytest.raises(ProviderUnavailable):
        provider.start("Hello", tools=[], system_instruction=SYSTEM_INSTRUCTION, deadline=10**12)
    assert len(client.interactions.calls) == 3
    assert provider.retry_count == 2


def test_time_budget_prevents_sleep_past_deadline():
    client = FakeClient([APIError(503)])
    provider = GeminiProvider(model="gemini-3.6-flash", fallback_models=[], client=client, sleep_fn=lambda _: None)
    with pytest.raises(Exception) as error:
        provider._call_with_retry(lambda: client.interactions.create(), deadline=0)
    assert type(error.value).__name__ == "TimeBudgetExceeded"
    assert len(client.interactions.calls) == 1


@pytest.mark.parametrize("code", [408, 429, 500, 502, 503, 504])
def test_transient_http_statuses_are_retryable(code):
    provider = GeminiProvider(model="gemini-3.6-flash", fallback_models=[], client=FakeClient([]), sleep_fn=lambda _: None)
    assert provider._is_retryable(APIError(code)) is True


def test_403_is_not_retryable():
    provider = GeminiProvider(model="gemini-3.6-flash", fallback_models=[], client=FakeClient([]), sleep_fn=lambda _: None)
    assert provider._is_retryable(APIError(403)) is False


def test_follow_up_does_not_switch_models_after_404():
    client = FakeClient([interaction(calls=[("get_metadata", {"item_id": "BAT-001"}, "c1")]), APIError(404)])
    provider = GeminiProvider(model="gemini-3.6-flash", fallback_models=["gemini-3.5-flash-lite"], client=client, sleep_fn=lambda _: None)
    first = provider.start("Inspect BAT-001", tools=[], system_instruction=SYSTEM_INSTRUCTION, deadline=10**12)
    assert first.interaction_id == "i1"
    with pytest.raises(ProviderUnavailable):
        provider.continue_interaction(first.interaction_id, [], tools=[], system_instruction=SYSTEM_INSTRUCTION, deadline=10**12)
    assert len(client.interactions.calls) == 2
    assert client.interactions.calls[1]["model"] == "gemini-3.6-flash"


def test_503_forever_after_tool_preserves_verified_observations():
    client = FakeClient([
        interaction(calls=[("get_metadata", {"item_id": "BAT-001"}, "c1")]),
        APIError(503), APIError(503), APIError(503),
    ])
    provider = GeminiProvider(model="gemini-3.6-flash", fallback_models=[], client=client, sleep_fn=lambda _: None)
    result = Agent(provider).run("Inspect BAT-001")
    assert result["status"] == "provider_unavailable"
    assert result["tool_calls"] == 1
    assert result["verified_facts"][0]["item_id"] == "BAT-001"
    assert result["retries"] == 2
    assert result["last_error_code"] == "503"


def test_api_timeout_error_is_retryable_and_falls_back():
    class APITimeoutError(Exception):
        pass

    client = FakeClient([
        APITimeoutError("Request timed out"),
        APITimeoutError("Request timed out"),
        APITimeoutError("Request timed out"),
        interaction(text="Recovered on fallback"),
    ])
    provider = GeminiProvider(model="gemini-3.6-flash", fallback_models=["gemini-3.5-flash-lite"], client=client, sleep_fn=lambda _: None)
    turn = provider.start("Hello", tools=[], system_instruction=SYSTEM_INSTRUCTION, deadline=10**12)
    assert turn.final_text == "Recovered on fallback"
    assert provider.model_used == "gemini-3.5-flash-lite"
    assert provider.fallback_used is True
