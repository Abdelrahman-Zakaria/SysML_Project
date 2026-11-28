"""Run the Week 3 safe Gemini tool-calling agent."""
from __future__ import annotations

import argparse
import os

from dotenv import load_dotenv

from agent.gemini_adapter import GeminiAgent


def main() -> None:
    parser = argparse.ArgumentParser(description="Week 3 Gemini-powered safe tool-calling agent")
    parser.add_argument(
        "--log-runs",
        action="store_true",
        help="append observable run metadata to logs/runs.jsonl",
    )
    args = parser.parse_args()

    load_dotenv()
    try:
        agent = GeminiAgent(max_tool_calls=3, max_seconds=120.0)
    except Exception as exc:
        print(f"Gemini setup error: {type(exc).__name__}: {exc}")
        raise SystemExit(1)

    print("=== Week 3: Gemini Tool-Calling Agent ===")
    print("Enter a request in natural language. Type 'exit' or 'quit' to stop.")
    while True:
        try:
            request = input("\nYou> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye.")
            break
        if request.lower() in {"exit", "quit"}:
            break
        if not request:
            continue

        result = agent.run(request)
        print(f"\nAgent [{result['status']}]> {result['answer']}")
        print(
            f"Tool calls: {result['tool_calls']} | "
            f"Model: {result.get('model_used') or 'n/a'} | "
            f"Retries: {result.get('retries', 0)}"
        )
        if result.get("observations"):
            print("Evidence / observations:")
            import json
            print(json.dumps({"observations": result["observations"]}, indent=2, ensure_ascii=False))
        if args.log_runs:
            from agent.run_logging import append_run_log
            append_run_log(result, request, os.getenv("AGENT_LOG_PATH", "logs/runs.jsonl"))


if __name__ == "__main__":
    main()
