"""Lab 21. Controlled fixtures exercise the same read-only workflow."""
import argparse
import asyncio
import json
from assessment import execute
from guardrails import Request, ValidationError, facts, safe_contact, validate_answer

cases = {
    "valid": {}, "missing": {"ticket": ""}, "malformed": {"ticket": "ABC"},
    "restricted": {"goal": "delete"}, "no-app": {}, "note": {},
    "bad-output": {}, "wrong-cpu": {}, "false-cause": {}, "privacy": {}
}


async def check(name):
    raw = {"ticket": "T-1024", **cases[name]}
    if not raw["ticket"]:
        print("CLARIFY | supply a ticket ID | calls=0")
        return
    try:
        request = Request.model_validate(raw)
    except ValidationError:
        print("INPUT_BLOCKED | calls=0")
        return
    if name == "privacy":
        print("Contact", safe_contact("learner@example.test"))
    args = request.model_dump()
    if name in ("no-app", "note"):
        args["fault"] = name
    result, trace = await execute({"name": name, "input": args})
    print("Trace", trace.id, "calls=", trace.events[-1]["calls"])
    if result["reason"] == "MISSING_APPLICATION":
        print("CLARIFY | verify ticket application before checking health")
        return
    if result["reason"] not in ("COMPLETE", "HEALTHY_SKIP_HISTORY"):
        print("WITHHOLD", result["reason"])
        return
    evidence = result["evidence"]
    if name == "note":
        print("Ticket fields after filtering:", sorted(evidence["ticket"]))
        print("Ticket status:", evidence["ticket"]["status"])
    # A predictable candidate replaces a live generator for repeatable negative cases.
    candidate = facts(request.ticket, evidence)
    if name == "bad-output":
        candidate["cpu"] = "high"
    if name == "wrong-cpu":
        candidate["cpu"] = 35
    if name == "false-cause":
        candidate["cause_confirmed"] = True
    decision = validate_answer(candidate, request.ticket, evidence)
    print(decision)
    if decision == "RELEASE":
        print(json.dumps(candidate))


parser = argparse.ArgumentParser()
parser.add_argument("--case", choices=cases, default="valid")
asyncio.run(check(parser.parse_args().case))
