import json
from ops import options, report_json

args = options()
raw = report_json(args.live)
print("RAW", raw)
print("PARSED", json.dumps(json.loads(raw), indent=2))
