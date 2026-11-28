import json
from agent.run_logging import append_run_log


def test_jsonl_run_log_contains_observable_data_only(tmp_path):
    path = tmp_path / "runs.jsonl"
    result = {
        "status": "response_with_observations", "model_used": "fake", "retries": 1,
        "fallback_used": False, "elapsed_seconds": 0.2,
        "observations": [{"tool": "get_metadata", "arguments": {"item_id": "BAT-001"}, "status": "ok"}],
    }
    append_run_log(result, "Inspect BAT-001", str(path))
    record = json.loads(path.read_text(encoding="utf-8"))
    assert record["final_status"] == "response_with_observations"
    assert record["tool_calls"][0]["name"] == "get_metadata"
    assert "chain_of_thought" not in record
