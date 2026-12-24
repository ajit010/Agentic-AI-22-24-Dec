"""Independent expectations remain fixed while we change the workflow."""
import json
from pathlib import Path
from jsonschema import validate, ValidationError
from team import run
from telemetry import Trace, current

ROOT = Path(__file__).parent
CASES = json.loads((ROOT / "cases.json").read_text(encoding="utf-8"))
GOLD = json.loads((ROOT / "expected_records.json").read_text(encoding="utf-8"))
SCHEMA = {
    "type": "object",
    "required": ["reason", "report", "attempts", "evidence"],
    "properties": {
        "reason": {"type": "string", "minLength": 1},
        "report": {"type": "string", "minLength": 1},
        "attempts": {"type": "integer", "minimum": 0},
        "evidence": {"type": "object"}
    }
}


async def execute(case, live=False, regression=False):
    trace = Trace(case["name"], case["input"]["ticket"])
    token = current.set(trace)
    trace.add("start", mode="live" if live else "offline", regression=regression)
    try:
        result = await run(**case["input"], live=live, regression=regression)
    except Exception as exc:
        trace.add("error", error=type(exc).__name__)
        result = dict(reason="EXECUTION_ERROR", attempts=0, evidence={}, report="Execution failed.")
    finally:
        current.reset(token)
    trace.finish(result.get("reason", "NO_REASON"))
    return result, trace


def grade(case, result, trace):
    try:
        validate(result, SCHEMA)
    except ValidationError as exc:
        return {"schema": exc.message}
    ticket = case["input"]["ticket"]
    record = GOLD["tickets"].get(ticket, {})
    app = record.get("application")
    known = {"ticket": record, "health": GOLD["health"].get(app),
             "history": GOLD["history"].get(app)}
    expected = {role: known[role] for role in case["evidence"]}
    workers = [e["role"] for e in trace.events if e["event"] == "delegate"]
    calls = [e for e in trace.events if e["event"] == "mcp_call"]
    targets = [ticket if name == "get_ticket_status" else app for name in case["calls"]]
    checks = {
        "reason": (case["reason"], result["reason"]),
        "workers": (case["workers"], workers),
        "attempts": (len(case["workers"]), result["attempts"]),
        "calls": (case["calls"], [e["tool"] for e in calls]),
        "targets": (targets, [e["target"] for e in calls]),
        "evidence": (expected, result["evidence"]),
        "report": (case["report"], result["report"])
    }
    return {key: {"expected": want, "actual": got}
            for key, (want, got) in checks.items() if want != got}
