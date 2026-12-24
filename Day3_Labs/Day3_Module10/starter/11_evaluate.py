"""Lab 19. A nonzero exit status signals a failed check."""
import argparse
import asyncio
import json
from assessment import CASES, execute, grade
from telemetry import OUT


async def evaluate(args):
    rows = []
    for case in CASES:
        if args.case and case["name"] != args.case:
            continue
        result, trace = await execute(case, regression=args.regression)
        errors = grade(case, result, trace)
        status = "FAIL" if errors else "PASS"
        print(status, case["name"], result.get("reason"), ", ".join(errors))
        if "calls" in errors:
            print("  Expected", errors["calls"]["expected"])
            print("  Actual  ", errors["calls"]["actual"])
        rows.append(dict(case=case["name"], status=status, differences=errors,
                         request_id=trace.id, metrics=trace.events[-1]))
    passed = sum(r["status"] == "PASS" for r in rows)
    print(f"{passed}/{len(rows)} passed ({100*passed/len(rows):.1f}%)")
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
raise SystemExit(asyncio.run(evaluate(parser.parse_args())))
