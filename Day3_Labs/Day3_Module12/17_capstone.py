"""Lab 28. A local service-desk client and evidence check for the Module 11 API."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re

from dotenv import dotenv_values
import httpx

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "results"
TOOLS = ["get_ticket_status", "get_application_health", "get_incident_history"]
ROLES = ["ticket", "health", "history"]
PAYMENT = {"ticket_id": "T-1024", "goal": "investigate"}
CHANGE = {**PAYMENT, "goal": "restart"}


def require(condition, message):
    if not condition:
        raise SystemExit("CHECK FAILED: " + message)


def api(path, expected, body=None, role="operator"):
    key = keys[role.upper() + "_KEY"]
    response = client.request("POST" if body is not None else "GET", path,
                              headers={"X-API-Key": key}, json=body)
    row = response.json()
    print(response.status_code, path, row.get("status", row.get("detail")),
          row.get("reason", ""), row.get("request_id", ""))
    require(response.status_code == expected, f"Expected HTTP {expected}. Check the lab step and data.json.")
    return row


def trace_check(request_id, count, reason, failed=False):
    require(re.fullmatch("[a-f0-9]{32}", request_id), "Use the full request ID.")
    path = OUT / (request_id + ".jsonl")
    require(path.is_file(), "Use the same folder as the running API.")
    events = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    require(events and all(e["request_id"] == request_id for e in events), "Trace mismatch")
    require([e["steps"] for e in events if e["event"] == "plan"] == [ROLES], "Unexpected plan")
    workers = [e["role"] for e in events if e["event"] == "delegate"]
    calls = [e for e in events if e["event"] == "mcp_call"]
    results = [e for e in events if e["event"] == "mcp_result"]
    require(workers == ROLES[:count], "Worker order changed")
    require([e["tool"] for e in calls] == TOOLS[:count], "Unexpected tool order")
    require([e["tool"] for e in results] == TOOLS[:count], "Missing or mismatched tool result")
    service = "orders-api" if events[0]["ticket"] == "T-1025" else "payment-api"
    require([e["target"] for e in calls] == [events[0]["ticket"]] + [service]*(count-1), "Wrong target")
    statuses = ["OK"] * count
    if failed:
        statuses[-1] = "ERROR"
    require([e["status"] for e in results] == statuses, "Unexpected MCP outcome")
    final = events[-1]
    require(final["event"] == "end" and final["reason"] == reason and final["calls"] == count,
            "Incorrect ending")
    print("   ", ", ".join(f"{e['tool']}={e['status']}" for e in results))
    return f"{request_id} | {reason} | {count} | {final['elapsed_ms']}"


def investigate():
    api("/investigate", 422, {"goal": "investigate"})
    api("/investigate", 422, {**PAYMENT, "goal": "delete"})
    a = api("/investigate", 200, PAYMENT)
    require(a["status"] == "COMPLETE" and a["facts"] == dict(ticket="T-1024",
            application="payment-api", cpu=96, http=503, cause_confirmed=False)
            and "Previous T-0988" in a["report"], "Payment evidence mismatch")
    print(a["report"])
    first = trace_check(a["request_id"], 3, "COMPLETE")
    b = api("/investigate", 200, {"ticket_id": "T-1025", "goal": "investigate"})
    require(b["reason"] == "HEALTHY_SKIP_HISTORY" and b["facts"]["http"] == 200,
            "Check the healthy route")
    second = trace_check(b["request_id"], 2, "HEALTHY_SKIP_HISTORY")
    return [first, second], "Missing input and delete returned 422. Payment cause remains unconfirmed."


def outage():
    rows = []
    for body in (PAYMENT, CHANGE):
        r = api("/investigate", 503, body)
        require(r["status"] == "ESCALATE" and r["reason"] == "HEALTH_UNAVAILABLE"
                and r["facts"] is None and "PARTIAL" in r["report"]
                and "CPU" not in r["report"] and "HTTP" not in r["report"], "Unsafe partial answer")
        print(r["report"])
        rows.append(trace_check(r["request_id"], 2, "HEALTH_UNAVAILABLE", failed=True))
    return rows, "Both reads and restart requests escalated. No pending change was created."


def request_change():
    r = api("/investigate", 202, CHANGE)
    require(r["status"] == "PENDING", "No pending request")
    rid = r["request_id"]
    lines = [trace_check(rid, 3, "COMPLETE")]
    api("/approval", 403, dict(request_id=rid, decision="approve", application="payment-api"))
    review = api("/requests/"+rid, 200, role="approver")
    require(review["status"] == "PENDING", "Unexpected decision")
    print("Review before deciding:", review["report"])
    print("Use this pending request ID:", rid)
    return lines, "Operator approval returned 403. Awaiting an explicit human decision."


def decide(rid, decision):
    require(rid and re.fullmatch("[a-f0-9]{32}", rid), "Supply --id with the pending ID")
    previous = api("/requests/"+rid, 200, role="approver")
    require(previous["status"] == "PENDING" and previous["ticket_id"] == "T-1024"
            and previous["goal"] == "restart" and previous["facts"]["application"] == "payment-api",
            "Expected a pending payment-api restart for T-1024")
    rows = [trace_check(rid, 3, "COMPLETE")]
    action = dict(request_id=rid, decision=decision, application="payment-api")
    api("/approval", 409, {**action, "application": "orders-api"}, "approver")
    r = api("/approval", 200, action, "approver")
    state = r["status"]
    if decision == "approve":
        require(state in ("SIMULATED_RESTART", "STALE_OR_UNAVAILABLE"), "Unexpected approval outcome")
        require(r["review_trace"] != rid, "Missing fresh trace")
        if state == "SIMULATED_RESTART":
            rows.append(trace_check(r["review_trace"], 3, "COMPLETE"))
        else:
            print("STOP: reassess the evidence. Review trace:", r["review_trace"])
    else:
        require(state == "REJECTED" and "review_trace" not in r, "Unexpected rejection outcome")
    api("/approval", 409, action, "approver")
    saved = api("/requests/"+rid, 200, role="approver")
    require(saved["status"] == state, "Decision not persisted")
    return rows, f"Decision outcome **{state}**. Wrong target and repeated decision both returned 409."


def save(step, rows, note):
    report = OUT / "capstone.md"
    with report.open("a", encoding="utf-8") as f:
        f.write(f"\n## {step} ({datetime.now(timezone.utc).isoformat()})\n\n{note}\n\n")
        f.write("Trace ID | Investigation reason | MCP calls | Elapsed ms\n---|---|---:|---:\n")
        f.write("\n".join(rows)+"\n")
    print("Checks passed. Evidence appended to", report)


parser = argparse.ArgumentParser()
parser.add_argument("step", choices=["investigate", "outage", "request", "approve", "reject"])
parser.add_argument("--id")
parser.add_argument("--port", type=int, default=8000)
args = parser.parse_args()
keys = {**dotenv_values(ROOT / "lab.env"), **os.environ}
require(keys.get("OPERATOR_KEY") and keys.get("APPROVER_KEY"), "Run 15_setup.py first")
try:
    with httpx.Client(base_url=f"http://127.0.0.1:{args.port}", timeout=90, trust_env=False) as client:
        steps = {"investigate": investigate, "outage": outage, "request": request_change}
        result = steps[args.step]() if args.step in steps else decide(args.id, args.step)
        save(args.step, *result)
except httpx.HTTPError as exc:
    raise SystemExit(f"{type(exc).__name__}: verify that the local API is running on port {args.port}.")
