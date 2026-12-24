"""Lab 20. Follow one investigation, including its actual dispatches."""
import argparse
import asyncio
from assessment import CASES, execute, grade
from telemetry import OUT


async def inspect_run(args):
    name = "unhealthy" if args.case == "transient" else args.case
    case = next(c for c in CASES if c["name"] == name)
    if args.case == "transient":
        case = {**case, "name": "transient", "input": {**case["input"], "fault": "transient"}}
    result, trace = await execute(case, live=args.live)
    print("Request", trace.id)
    for event in trace.events:
        details = " ".join(f"{k}={v}" for k, v in event.items()
                           if k not in ("request_id", "ticket", "case", "time", "elapsed_ms", "event"))
        print(f"{event['elapsed_ms']:9.2f} ms  {event['event']:12} {details}")
    print("Report:", result.get("report"))
    print("Trace:", OUT / (trace.id + ".jsonl"))
    errors = grade(case, result, trace)
    if args.case == "transient" and trace.events[-1]["retries"] != 1:
        errors["retries"] = "Expected one retry"
    print("FAIL " + ", ".join(errors) if errors else "PASS")
    return int(bool(errors))


parser = argparse.ArgumentParser()
parser.add_argument("--case", default="unhealthy", choices=[c["name"] for c in CASES]+["transient"])
parser.add_argument("--live", action="store_true")
args = parser.parse_args()
if args.live and args.case not in ("unhealthy", "healthy", "status"):
    parser.error("For live mode choose unhealthy, healthy or status.")
raise SystemExit(asyncio.run(inspect_run(args)))
