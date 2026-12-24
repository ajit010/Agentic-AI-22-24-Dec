"""Lab 27. Send HTTP requests only to a local port, including an SSH tunnel."""
import argparse
import os
from pathlib import Path
import httpx
from dotenv import dotenv_values

parser = argparse.ArgumentParser()
parser.add_argument("--port", type=int, default=8000)
args = parser.parse_args()
keys = {**dotenv_values(Path(__file__).with_name("lab.env")), **os.environ}
operator, approver = keys["OPERATOR_KEY"], keys["APPROVER_KEY"]
count = 0


def check(name, path, code, key=None, data=None, **expected):
    global count
    headers = {"X-API-Key": key} if key else {}
    r = client.request("GET" if data is None else "POST", path, headers=headers, json=data)
    if r.status_code != code:
        raise SystemExit(f"FAIL {name}: expected HTTP {code}, got {r.status_code}")
    row = r.json()
    for field, value in expected.items():
        if row.get(field) != value:
            raise SystemExit(f"FAIL {name}: unexpected {field}")
    count += 1
    print("PASS", name, code, row.get("status", ""))
    return row


with httpx.Client(base_url=f"http://127.0.0.1:{args.port}", timeout=90, trust_env=False) as client:
    case = {"ticket_id": "T-1024"}
    restart = dict(case, goal="restart")
    check("liveness", "/health", 200, status="up")
    check("missing key", "/investigate", 401, data=case)
    check("invalid ticket", "/investigate", 422, operator, {"ticket_id": "ABC"})
    check("no ticket", "/investigate", 422, operator, {})
    check("restricted goal", "/investigate", 422, operator, dict(case, goal="delete"))
    check("wrong role", "/investigate", 403, approver, restart)
    result = check("unhealthy", "/investigate", 200, operator, case, status="COMPLETE",
                   calls=3, facts=dict(ticket="T-1024", application="payment-api",
                                       cpu=96, http=503, cause_confirmed=False))
    check("lookup", "/requests/"+result["request_id"], 200, operator, ticket_id="T-1024")
    check("unknown", "/investigate", 404, operator, {"ticket_id": "T-9999"}, reason="TICKET_NOT_FOUND")
    check("healthy", "/investigate", 200, operator, {"ticket_id": "T-1025"}, calls=2,
          reason="HEALTHY_SKIP_HISTORY")
    check("healthy restart", "/investigate", 200, operator, dict(restart,ticket_id="T-1025"),status="NO_ACTION")
    check("status only", "/investigate", 200, operator, dict(case,goal="status"),calls=1,facts=None)
    pending = check("request", "/investigate", 202, operator, restart, status="PENDING")
    action = dict(request_id=pending["request_id"], decision="approve", application="payment-api")
    check("self approval", "/approval", 403, operator, action)
    check("wrong target", "/approval", 409, approver, dict(action,application="orders-api"))
    check("approve", "/approval", 200, approver, action, status="SIMULATED_RESTART")
    check("duplicate", "/approval", 409, approver, action)
    check("saved result", "/requests/"+action["request_id"], 200, approver, status="SIMULATED_RESTART")
    second = check("new request", "/investigate", 202, operator, restart, status="PENDING")
    check("reject", "/approval", 200, approver,
          dict(action, request_id=second["request_id"], decision="reject"),status="REJECTED")
print(f"{count} HTTP checks passed")
