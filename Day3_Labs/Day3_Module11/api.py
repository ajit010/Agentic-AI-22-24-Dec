"""Lab 25. Single-process classroom API. All restart decisions are simulated."""
import asyncio
from contextlib import closing
import json
import os
from pathlib import Path
import secrets
import sqlite3
from typing import Literal

from dotenv import load_dotenv
from fastapi.security import APIKeyHeader
from fastapi import FastAPI, Security, HTTPException, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import Field

from assessment import execute
from guardrails import StrictRecord, facts, validate_answer
from latency import classify
from telemetry import OUT

load_dotenv(Path(__file__).with_name("lab.env"))
OPERATOR = os.environ.get("OPERATOR_KEY", "")
APPROVER = os.environ.get("APPROVER_KEY", "")
if min(len(OPERATOR), len(APPROVER)) < 32 or OPERATOR == APPROVER:
    raise RuntimeError("Run python 15_setup.py and supply two different lab keys.")
LIMIT = float(os.getenv("LIMIT_MS", "2000"))
classify(0, LIMIT)  # Refuse invalid configuration at startup.
ENV = os.getenv("LAB_ENV", "classroom")
app = FastAPI(title="IT Operations Assistant", version="1.0.0")
key_header = APIKeyHeader(name="X-API-Key", auto_error=False)
slots = asyncio.Semaphore(2)
OUT.mkdir(exist_ok=True)
DB = OUT / "requests.sqlite"
with closing(sqlite3.connect(DB)) as db:
    db.execute("CREATE TABLE IF NOT EXISTS requests (id TEXT PRIMARY KEY, body TEXT, snapshot TEXT)")
    db.commit()


class Investigation(StrictRecord):
    ticket_id: str = Field(pattern=r"^T-[0-9]{4}$", examples=["T-1024"])
    goal: Literal["status", "health", "investigate", "restart"] = "investigate"


class Decision(StrictRecord):
    request_id: str = Field(pattern=r"^[0-9a-f]{32}$")
    decision: Literal["approve", "reject"]
    application: Literal["payment-api", "orders-api"]


@app.exception_handler(RequestValidationError)
async def invalid_input(request, exc):
    return JSONResponse(status_code=422, content={"detail": "Check the required fields and permitted values."})


def identity(key):
    for role, secret in (("operator", OPERATOR), ("approver", APPROVER)):
        if key and secrets.compare_digest(key.encode(), secret.encode()):
            return role
    raise HTTPException(401, "Missing or invalid X-API-Key")


def lookup(request_id):
    with closing(sqlite3.connect(DB)) as db:
        row = db.execute("SELECT body,snapshot FROM requests WHERE id=?", (request_id,)).fetchone()
    if not row:
        raise HTTPException(404, "Unknown request")
    return json.loads(row[0]), json.loads(row[1])


async def investigate(ticket, goal):
    async with slots:
        return await execute({"name": "api", "input": {"ticket": ticket, "goal": goal}})


@app.get("/health")
def health():
    return {"status": "up", "environment": ENV, "version": app.version,
            "model_mode": "scripted", "limit_ms": LIMIT}


@app.post("/investigate")
async def submit(body: Investigation, response: Response, x_api_key: str | None = Security(key_header)):
    if identity(x_api_key) != "operator":
        raise HTTPException(403, "Operator key required")
    change = body.goal == "restart"
    goal = "investigate" if change else body.goal
    result, trace = await investigate(body.ticket_id, goal)
    evidence, reason = result["evidence"], result["reason"]
    last = trace.events[-1]
    status = "COMPLETE"
    if reason == "TICKET_NOT_FOUND":
        status, response.status_code = "NOT_FOUND", 404
    elif reason not in {"COMPLETE", "HEALTHY_SKIP_HISTORY"}:
        status, response.status_code = "ESCALATE", 503
    elif change:
        eligible = (evidence["ticket"]["status"] == "OPEN" and
                    evidence["health"]["health"] == "UNHEALTHY")
        status = "PENDING" if eligible else "NO_ACTION"
        if eligible:
            response.status_code = 202
    answer = None
    if "health" in evidence:
        answer = facts(body.ticket_id, evidence)
        if validate_answer(answer, body.ticket_id, evidence) != "RELEASE":
            raise HTTPException(502, "Output validation failed")
    record = dict(request_id=trace.id, ticket_id=body.ticket_id, goal=body.goal,
                  status=status, reason=reason, report=result["report"], facts=answer,
                  calls=last["calls"], elapsed_ms=last["elapsed_ms"],
                  latency=classify(last["elapsed_ms"], LIMIT))
    with closing(sqlite3.connect(DB)) as db:
        db.execute("INSERT INTO requests VALUES (?,?,?)",
                   (trace.id, json.dumps(record), json.dumps(evidence)))
        db.commit()
    print(json.dumps({"id": trace.id, "status": status, "reason": reason,
                      "calls": last["calls"], "ms": last["elapsed_ms"]}), flush=True)
    return record


@app.get("/requests/{request_id}")
def review(request_id: str, x_api_key: str | None = Security(key_header)):
    identity(x_api_key)
    return lookup(request_id)[0]


@app.post("/approval")
async def decide(body: Decision, x_api_key: str | None = Security(key_header)):
    if identity(x_api_key) != "approver":
        raise HTTPException(403, "Approver key required")
    record, snapshot = lookup(body.request_id)
    if record["status"] != "PENDING":
        raise HTTPException(409, "Request is not pending")
    if body.application != snapshot["ticket"]["application"]:
        raise HTTPException(409, "Target mismatch")
    original = json.dumps(record)
    outcome = "REJECTED"
    if body.decision == "approve":
        fresh, trace = await investigate(record["ticket_id"], "investigate")
        record["review_trace"] = trace.id
        if fresh["reason"] == "COMPLETE" and fresh["evidence"] == snapshot:
            outcome = "SIMULATED_RESTART"
        else:
            outcome = "STALE_OR_UNAVAILABLE"
    record["status"] = outcome
    record["decision"] = body.decision
    with closing(sqlite3.connect(DB)) as db:
        changed = db.execute("UPDATE requests SET body=? WHERE id=? AND body=?",
                             (json.dumps(record), body.request_id, original))
        db.commit()
    if changed.rowcount != 1:
        raise HTTPException(409, "Another reviewer already decided")
    print(json.dumps({"id": body.request_id, "status": outcome}), flush=True)
    return record
