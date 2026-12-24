"""Lab 19. A nonzero exit status signals a failed check."""
import argparse
import asyncio
import json
from assessment import CASES, execute, grade
from telemetry import OUT
from latency import classify, valid_ms


async def evaluate(args):
    rows = []
    for case in CASES:
        if args.case and case["name"] != args.case:
            continue
        result, trace = await execute(case, regression=args.regression)
        errors = grade(case, result, trace)
        status = "FAIL" if errors else "PASS"
        elapsed = trace.events[-1].get("elapsed_ms")
        speed = classify(elapsed, args.limit_ms)
        print(status, case["name"], result.get("reason"), elapsed, "ms", speed, ", ".join(errors))
        if "calls" in errors:
            print("  Expected", errors["calls"]["expected"])
            print("  Actual  ", errors["calls"]["actual"])
        rows.append(dict(case=case["name"], status=status, differences=errors,
                         latency=speed, limit_ms=args.limit_ms,
                         request_id=trace.id, metrics=trace.events[-1]))
    passed = sum(r["status"] == "PASS" for r in rows)
    print(f"{passed}/{len(rows)} passed ({100*passed/len(rows):.1f}%)")
    for label in ("OK", "SLOW", "UNKNOWN"):
        print(label, sum(r["latency"] == label for r in rows))
    name = "regression" if args.regression else "baseline"
    if args.case:
        name += "-" + args.case
    path = OUT / (name + ".json")
    path.write_text(json.dumps(rows, indent=2), encoding="utf-8")
    print("Report:", path)
    return int(passed != len(rows))


parser = argparse.ArgumentParser()
parser.add_argument("--case", choices=[c["name"] for c in CASES])
parser.add_argument("--regression", action="store_true", help="Disable the healthy-service shortcut")
parser.add_argument("--limit-ms", type=float, default=2000, help="Positive threshold in milliseconds")
args = parser.parse_args()
if not valid_ms(args.limit_ms) or args.limit_ms == 0:
    parser.error("--limit-ms must be positive and finite")
raise SystemExit(asyncio.run(evaluate(args)))
