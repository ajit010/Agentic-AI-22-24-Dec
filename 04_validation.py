import json
from pydantic import ValidationError
from ops import Report, options, report_json

args = options(["normal", "fenced", "extra", "unsafe", "wrong"])
raw = report_json(args.live)
if args.case == "fenced":
    raw = "```json\n" + raw + "\n```"
elif args.case != "normal":
    edits = {"extra": {"debug": True}, "unsafe": {"action": "RESTART"},
             "wrong": {"ticket_id": "T-9999"}}
    raw = json.dumps(json.loads(raw) | edits[args.case])

print("INPUT", raw)
try:
    report = Report.model_validate_json(raw)
except ValidationError as exc:
    print("REJECT", exc.errors()[0]["type"])
else:
    if (report.ticket_id, report.application) != ("T-1024", "payment-api"):
        print("BLOCK: source mismatch")
    elif report.action != "INVESTIGATE" or report.cause_confirmed:
        print("BLOCK: unsupported decision")
    else:
        print("PASS", report.summary)
