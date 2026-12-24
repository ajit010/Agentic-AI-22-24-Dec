"""Lab 22. CLI roles simulate identities. SQLite stores only local lab decisions."""
import argparse
import asyncio
import json
import sqlite3
import time
from pathlib import Path
from assessment import execute
from guardrails import Request, ValidationError

RIGHTS = {
    "viewer": {"read"},
    "operator": {"read", "request", "review"},
    "approver": {"read", "request", "review", "approve", "reject"}
}
SCENARIOS = {
    "normal": {}, "outage": {"fault": "outage"}, "model-down": {"fault": "model-down"},
    "wrong-target": {"fault": "wrong-target"}, "budget": {"budget": 1}
}


def take_slot(db, actor):
    # A separate local exercise uses a two-request rolling window.
    now = time.time()
    db.execute("DELETE FROM slots WHERE at <= ?", (now-60,))
    count = db.execute("SELECT count(*) FROM slots WHERE actor=?", (actor,)).fetchone()[0]
    if count >= 2:
        return False
    db.execute("INSERT INTO slots VALUES (?,?)", (actor, now))
    return True


async def inspect_ticket(ticket, scenario):
    params = {"ticket": ticket, **SCENARIOS[scenario]}
    result, trace = await execute({"name": scenario, "input": params})
    print("WORKFLOW", result["reason"], "calls=", trace.events[-1]["calls"])
    return result


async def handle(db, args):
    actor, action = args.role, args.action
    if action == "burst":
        for i in range(3):
            print(i+1, "ADMITTED" if take_slot(db, actor) else "RATE_LIMITED")
        return "DEMO_COMPLETE"
    if action not in RIGHTS[actor]:
        return "DENIED"
    if action in ("read", "request"):
        try:
            Request(ticket=args.ticket)
        except ValidationError:
            return "INPUT_BLOCKED"
        result = await inspect_ticket(args.ticket, args.case)
        if action == "read":
            return result["report"]
        data = result["evidence"]
        if result["reason"] != "COMPLETE":
            return "NO_ACTION" if result["reason"] == "HEALTHY_SKIP_HISTORY" else "ESCALATE"
        if data["ticket"]["status"] != "OPEN" or data["health"]["health"] != "UNHEALTHY":
            return "NO_ACTION"
        app = data["ticket"]["application"]
        try:
            db.execute("INSERT INTO changes VALUES (?,?,?,?,?,'PENDING',NULL)",
                       (args.id, actor, args.ticket, app, json.dumps(data, sort_keys=True)))
        except sqlite3.IntegrityError:
            return "ID_EXISTS"
        return f"PENDING {args.id} SIMULATED_RESTART {app}"

    row = db.execute("SELECT * FROM changes WHERE id=?", (args.id,)).fetchone()
    if row is None:
        return "UNKNOWN_REQUEST"
    if action == "review":
        return f"{row['state']} {row['ticket']} SIMULATED_RESTART {row['app']} by {row['owner']}"
    if row["state"] != "PENDING":
        return "ALREADY_DECIDED"
    if actor == row["owner"]:
        return "SELF_APPROVAL_BLOCKED"
    outcome = "REJECTED"
    if action == "approve":
        if args.confirm != row["app"]:
            return "CONFIRM_TARGET"
        fresh = await inspect_ticket(row["ticket"], "normal")
        if fresh["reason"] != "COMPLETE" or fresh["evidence"] != json.loads(row["snapshot"]):
            outcome = "STALE_OR_UNAVAILABLE"
        else:
            outcome = "SIMULATED_RESTART"
    updated = db.execute("UPDATE changes SET state=?, reviewer=? WHERE id=? AND state='PENDING'",
                         (outcome, actor, args.id))
    return outcome if updated.rowcount == 1 else "ALREADY_DECIDED"


parser = argparse.ArgumentParser()
parser.add_argument("action", choices=["read", "request", "review", "approve", "reject", "delete", "burst"])
parser.add_argument("--role", choices=RIGHTS, required=True)
parser.add_argument("--ticket", default="T-1024")
parser.add_argument("--id")
parser.add_argument("--confirm")
parser.add_argument("--case", choices=SCENARIOS, default="normal")
args = parser.parse_args()
if args.action in ("request", "review", "approve", "reject") and not args.id:
    parser.error("Supply --id for the change request")
if args.action not in ("read", "request") and args.case != "normal":
    parser.error("--case applies only to read or request")
with sqlite3.connect(Path(__file__).with_name("policy.sqlite")) as db:
    db.row_factory = sqlite3.Row
    db.execute("""CREATE TABLE IF NOT EXISTS changes
        (id TEXT PRIMARY KEY, owner TEXT, ticket TEXT, app TEXT, snapshot TEXT, state TEXT, reviewer TEXT)""")
    db.execute("CREATE TABLE IF NOT EXISTS slots (actor TEXT, at REAL)")
    print(asyncio.run(handle(db, args)))
