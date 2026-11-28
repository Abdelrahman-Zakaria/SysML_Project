"""Gemini Interactions API adapter: SDK access, retry, Gemini model fallback, and parsing."""
from __future__ import annotations
import json
import os
import time
from typing import Any, Callable

import httpx

from .config import DEFAULT_MODEL, parse_fallback_models
from .types import ParsedTurn, ToolCall, ProviderUnavailable, TimeBudgetExceeded

from .prompts import SYSTEM_INSTRUCTION


def _get(value: Any, name: str, default=None):
    if isinstance(value, dict):
        return value.get(name, default)
    return getattr(value, name, default)


def parse_interaction(interaction: Any) -> ParsedTurn:
    """Convert SDK-specific Interaction/step objects to provider-neutral data."""
    parsed_calls: list[ToolCall] = []
    for step in (_get(interaction, "steps", []) or []):
        if _get(step, "type") != "function_call":
            continue
        arguments = _get(step, "arguments", {})
        if isinstance(arguments, str):
            try:
                arguments = json.loads(arguments)
            except json.JSONDecodeError:
                arguments = arguments
        parsed_calls.append(ToolCall(
            name=str(_get(step, "name", "")),
            arguments=arguments,
            call_id=str(_get(step, "id", "")),
        ))
    return ParsedTurn(
        interaction_id=_get(interaction, "id"),
        tool_calls=parsed_calls,
        final_text=str(_get(interaction, "output_text", "") or ""),
    )


class GeminiProvider:
    def __init__(
        self,
        model: str | None = None,
        fallback_models: list[str] | None = None,
        client=None,
        max_attempts: int = 3,
        request_timeout: float = 30.0,
        sleep_fn: Callable[[float], None] = time.sleep,
    ):
        self.requested_model = (model or os.getenv("GEMINI_MODEL", DEFAULT_MODEL)).strip() or DEFAULT_MODEL
        configured_fallbacks = fallback_models if fallback_models is not None else parse_fallback_models()
        self.fallback_models = list(dict.fromkeys(item for item in configured_fallbacks if item != self.requested_model))
        self.max_attempts = max_attempts
        self.request_timeout = request_timeout
        self.sleep_fn = sleep_fn
        self.client = client
        if self.client is None:
            api_key = os.getenv("GEMINI_API_KEY")
            if not api_key:
                raise RuntimeError("GEMINI_API_KEY is missing. Add it to your .env file.")
            from google import genai
            self.client = genai.Client(api_key=api_key)
        self.model_used: str | None = None
        self.retry_count = 0
        self.fallback_used = False
        self.last_error_code: str | None = None

    @staticmethod
    def _error_code(exc: Exception) -> str | None:
        for attr in ("code", "status_code", "status"):
            value = getattr(exc, attr, None)
            if value is not None:
                text = str(value)
                for code in ("408", "429", "500", "502", "503", "504", "400", "401", "403", "404"):
                    if code == text or code in text:
                        return code
        message = str(exc).lower()
        exc_type = type(exc).__name__.lower()
        if "timeout" in exc_type or "timed out" in message or "timeout" in message:
            return "408"
        if "connection" in exc_type or "getaddrinfo" in message:
            return "503"
        for code, tokens in {
            "408": ("408",), "429": ("429", "resource_exhausted", "too many requests"),
            "500": ("500",), "502": ("502",), "503": ("503", "unavailable", "overloaded"),
            "504": ("504",), "400": ("400",), "401": ("401",),
            "403": ("403",), "404": ("404", "not found"),
        }.items():
            if any(token in message for token in tokens):
                return code
        return None

    def _is_retryable(self, exc: Exception) -> bool:
        code = self._error_code(exc)
        if code in {"408", "429", "500", "502", "503", "504"}:
            return True
        if code in {"400", "401", "403", "404"}:
            return False
        exc_name = type(exc).__name__.lower()
        if "timeout" in exc_name or "connection" in exc_name or "network" in exc_name:
            return True
        return isinstance(exc, (TimeoutError, ConnectionError, httpx.TimeoutException, httpx.NetworkError, httpx.TransportError))

    def _call_with_retry(self, fn: Callable[[], Any], deadline: float):
        """Week 2 policy: 3 attempts, 1/2 second exponential waits, only transient errors."""
        attempts = 0

        def budgeted_sleep(delay: float):
            remaining = deadline - time.monotonic()
            if remaining <= delay:
                raise TimeBudgetExceeded("Not enough time remains for another retry delay.")
            self.sleep_fn(delay)

        try:
            from tenacity import Retrying, retry_if_exception, stop_after_attempt, wait_exponential
        except ImportError:
            Retrying = None

        if Retrying is not None:
            def before_sleep(_state):
                self.retry_count += 1
            retryer = Retrying(
                stop=stop_after_attempt(self.max_attempts),
                wait=wait_exponential(multiplier=1, min=1, max=4),
                retry=retry_if_exception(self._is_retryable),
                sleep=budgeted_sleep,
                before_sleep=before_sleep,
                reraise=True,
            )
            return retryer(fn)

        # Minimal stdlib retry fallback keeps unit tests independent of optional retry-library internals.
        while True:
            try:
                return fn()
            except Exception as exc:
                attempts += 1
                if not self._is_retryable(exc) or attempts >= self.max_attempts:
                    raise
                delay = min(4, 1 * (2 ** (attempts - 1)))
                budgeted_sleep(delay)
                self.retry_count += 1

    def _create(self, *, deadline: float, **kwargs):
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise TimeBudgetExceeded("Run time budget exhausted before provider request.")
        kwargs["timeout"] = min(self.request_timeout, remaining)
        return self.client.interactions.create(**kwargs)


    def start(self, user_request: str, *, tools: list, system_instruction: str, deadline: float) -> ParsedTurn:
        self.retry_count = 0
        self.fallback_used = False
        self.last_error_code = None
        self.model_used = None

        models = [self.requested_model] + [
            m for m in self.fallback_models
            if m != self.requested_model
        ]

        last_error: ProviderUnavailable | None = None

        for index, model_name in enumerate(models):
            try:
                interaction = self._call_with_retry(
                    lambda: self._create(
                        deadline=deadline,
                        model=model_name,
                        input=user_request,
                        tools=tools,
                        system_instruction=system_instruction,
                    ),
                    deadline,
                )

                self.model_used = model_name
                self.fallback_used = index > 0

                return parse_interaction(interaction)

            except TimeBudgetExceeded as exc:
                raise
                
            except Exception as exc:
                code = self._error_code(exc)
                self.last_error_code = code

                last_error = ProviderUnavailable(
                    type(exc).__name__,
                    error_code=code,
                )

                # Try the next model if this error is a missing model
                # or a temporary/retryable failure.
                should_try_fallback = (
                    code == "404" or self._is_retryable(exc)
                )

                if should_try_fallback and index < len(models) - 1:
                    continue

                raise last_error from exc

        raise last_error or ProviderUnavailable(
            "No configured Gemini model could be used."
        )


    def continue_interaction(
        self, interaction_id: str | None, function_results: list[dict], *,
        tools: list, system_instruction: str, deadline: float,
    ) -> ParsedTurn:
        if not interaction_id:
            raise ProviderUnavailable("Missing interaction ID for continuation.")
        try:
            interaction = self._call_with_retry(
                lambda: self._create(
                    deadline=deadline,
                    model=self.model_used or self.requested_model,
                    previous_interaction_id=interaction_id,
                    input=function_results,
                    tools=tools,
                    system_instruction=system_instruction,
                ),
                deadline,
            )
            return parse_interaction(interaction)
        except TimeBudgetExceeded:
            raise
        except Exception as exc:
            code = self._error_code(exc)
            self.last_error_code = code
            raise ProviderUnavailable(type(exc).__name__, error_code=code) from exc


class GeminiAgent:
    """Backward-friendly facade used by main.py; delegates to the shared Agent loop."""
    def __init__(self, model: str | None = None, max_tool_calls: int = 3, max_seconds: float = 120.0, provider=None):
        from .agent import Agent
        self.provider = provider or GeminiProvider(model=model)
        self.agent = Agent(self.provider, max_tool_calls=max_tool_calls, max_seconds=max_seconds)

    def run(self, user_request: str) -> dict:
        return self.agent.run(user_request)
