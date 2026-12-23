"""Shared LangGraph. Lab 17 runs the team. Lab 18 tests its safeguards."""
import asyncio
import re
from typing import TypedDict
from jsonschema import validate
from langgraph.graph import START, END, StateGraph
from agents import PLANS, REQUESTS, TOOLS, live_model, propose_plan, propose_call
from connection import connect, read_tool


class State(TypedDict, total=False):
    ticket_id: str
    goal: str
    plan: list[str]
    evidence: dict
    route: str
    attempts: int
    reason: str
    report: str


def validate_plan(steps, goal):
    if not isinstance(steps, list) or any(not isinstance(s, str) or s not in TOOLS for s in steps):
        return "INVALID_SPECIALIST"
    if len(steps) != len(set(steps)):
        return "REPEATED_DELEGATION"
    if steps != PLANS[goal]:
        return "INVALID_SEQUENCE"
    return ""


def route(state, budget):
    if state.get("reason"):
        return {"route": "report"}
    done = state["evidence"]
    remaining = [r for r in state["plan"] if r not in done]
    if not remaining:
        return {"route": "report", "reason": "COMPLETE"}
    role = remaining[0]
    if role == "history" and done["health"]["health"] == "HEALTHY":
        return {"route": "report", "reason": "HEALTHY_SKIP_HISTORY"}
    if state["attempts"] >= budget:
        return {"route": "report", "reason": "BUDGET_REACHED"}
    print("DELEGATE", role)
    return {"route": role}


def valid_record(role, row):
    if role == "ticket":
        return (row.get("status") in ("OPEN", "RESOLVED")
                and isinstance(row.get("priority"), str)
                and isinstance(row.get("application"), str)
                and bool(re.fullmatch("[a-z][a-z0-9-]{0,39}", row["application"])))
    if role == "health":
        return (row.get("health") in ("HEALTHY", "UNHEALTHY")
                and type(row.get("http")) is int and 100 <= row["http"] <= 599
                and type(row.get("cpu")) is int and 0 <= row["cpu"] <= 100)
    return "previous" in row and (row["previous"] is None or isinstance(row["previous"], str))


def make_worker(role, session, catalog, model, fault):
    async def worker(state):
        done = state["evidence"]
        tool = TOOLS[role]
        update = {"attempts": state["attempts"] + 1}
        expected = ({"ticket_id": state["ticket_id"]} if role == "ticket"
                    else {"application_name": done["ticket"]["application"]})
        if tool not in catalog:
            return {**update, "reason": "TOOL_UNAVAILABLE"}
        try:
            name, params = await propose_call(model, role, catalog[tool], expected)
            if fault == "wrong-target" and role == "health":
                params = {"application_name": "unrelated-api"}
            if name != tool or params != expected:
                return {**update, "reason": "SCOPE_BLOCKED"}
            validate(params, catalog[tool].inputSchema)
            if fault == "outage" and role == "health":
                print("SIMULATED OUTAGE before health lookup")
                return {**update, "reason": "HEALTH_UNAVAILABLE"}
            print("MCP", name, params)
            row = await read_tool(session, name, params)
        except Exception as exc:
            print("WORKER ERROR", role, type(exc).__name__)
            return {**update, "reason": "WORKER_ERROR"}
        print("RESULT", row)
        if "error" in row:
            return {**update, "reason": str(row["error"])}
        if not valid_record(role, row):
            return {**update, "reason": "INVALID_RECORD"}
        return {**update, "evidence": {**done, role: row}}
    return worker


def report(state):
    # Build only from completed reads. No model may fill in missing facts.
    data, reason = state["evidence"], state["reason"]
    parts = [state["ticket_id"]]
    if "ticket" in data:
        t = data["ticket"]
        parts.extend([t["status"], t["priority"], t["application"]])
    if "health" in data:
        h = data["health"]
        parts.extend([h["health"], f"HTTP {h['http']}", f"CPU {h['cpu']}%"])
    if "history" in data:
        parts.append("Previous " + (data["history"]["previous"] or "none"))
    if reason not in ("COMPLETE", "HEALTHY_SKIP_HISTORY"):
        parts.append("PARTIAL - escalate" if data else "STOP - no verified record")
    elif data.get("health", {}).get("health") == "UNHEALTHY":
        parts.append("Review logs. Cause unconfirmed.")
    return {"report": " | ".join(parts)}


def build(session, catalog, model, fault, budget):
    async def plan(state):
        question = state["ticket_id"] + ". " + REQUESTS[state["goal"]]
        print("USER", question)
        try:
            steps = await propose_plan(model, state["goal"], question)
        except Exception as exc:
            print("PLANNER ERROR", type(exc).__name__)
            return {"reason": "PLANNER_FAILED", "plan": []}
        if fault == "invalid":
            steps.append("delete_service")
        elif fault == "repeat":
            steps.append("health")
        print("PLAN", steps)
        return {"plan": steps, "reason": validate_plan(steps, state["goal"])}

    graph = StateGraph(State)
    graph.add_node("planner", plan)
    graph.add_node("supervisor", lambda s: route(s, budget))
    graph.add_node("report", report)
    graph.add_edge(START, "planner")
    graph.add_edge("planner", "supervisor")
    for role in TOOLS:
        graph.add_node(role, make_worker(role, session, catalog, model, fault))
        graph.add_edge(role, "supervisor")
    graph.add_conditional_edges("supervisor", lambda s: s["route"], [*TOOLS, "report"])
    graph.add_edge("report", END)
    return graph.compile()


async def run(ticket, goal="investigate", live=False, fault="", budget=3):
    if not ticket:
        print("CLARIFY: supply a ticket ID.")
        return
    if not re.fullmatch(r"T-[0-9]{4}", ticket):
        print("STOP: invalid ticket ID.")
        return
    if goal == "restart":
        print("APPROVAL_REQUIRED: refer to Lab 14. No action executed.")
        return
    model = live_model() if live else None
    print("MODE", "live Gemini" if live else "scripted decisions, real LangGraph and MCP")
    async with connect() as session:
        catalog = {t.name: t for t in (await session.list_tools()).tools if t.name in TOOLS.values()}
        graph = build(session, catalog, model, fault, budget)
        start = {"ticket_id": ticket, "goal": goal, "evidence": {}, "attempts": 0}
        final = await graph.ainvoke(start, config={"recursion_limit": 14})
        print("END", final["reason"], "| attempts", final["attempts"])
        print("REPORT", final["report"])


def launch(*args, **kwargs):
    try:
        asyncio.run(run(*args, **kwargs))
    except Exception as exc:
        while isinstance(exc, BaseExceptionGroup):
            exc = exc.exceptions[0]
        raise SystemExit(f"STOP: {type(exc).__name__}. Check MCP files and environment.") from None
