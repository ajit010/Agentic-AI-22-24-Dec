"""Lab 14. Save and resume a simulated change. No real service is touched."""
import argparse
from pathlib import Path
from typing import TypedDict

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import START, END, StateGraph
from langgraph.types import Command, interrupt
from investigation import investigate

DB = Path(__file__).with_name("approvals.sqlite")


class Change(TypedDict, total=False):
    ticket_id: str
    snapshot: dict
    decision: str
    simulation: str
    simulated_health: dict
    status: str


def inspect_ticket(state):
    snap = investigate(state["ticket_id"])
    print("EVIDENCE", snap["summary"])
    if snap.get("health", {}).get("health") != "UNHEALTHY" or snap["ticket"].get("status") != "OPEN":
        return {"snapshot": snap, "status": "NO_ACTION"}
    return {"snapshot": snap, "status": "PENDING"}


def approval(state):
    # On resume this node starts again. Keep side effects out of it.
    choice = interrupt({"ticket": state["ticket_id"], "action": "SIMULATED_RESTART",
                        "target": state["snapshot"]["ticket"]["application"]})
    return {"decision": choice}


def reject(state):
    return {"status": "REJECTED"}


def apply_change(state):
    # Re-read the lab evidence in this new process before simulating a change.
    if investigate(state["ticket_id"]) != state["snapshot"]:
        return {"status": "STALE_EVIDENCE"}
    print("SIMULATED RESTART", state["snapshot"]["ticket"]["application"])
    after = dict(state["snapshot"]["health"])
    if state["simulation"] == "recover":
        after.update(health="HEALTHY", http=200, available=after["desired"])
    return {"simulated_health": after, "status": "SIMULATED"}


def verify(state):
    after = state["simulated_health"]
    ok = (after["health"] == "HEALTHY" and after["http"] == 200
          and after["available"] == after["desired"])
    print("SIMULATED CHECK", after["health"], after["http"])
    return {"status": "VERIFIED_IN_SIMULATION" if ok else "ESCALATE"}


def build(saver):
    graph = StateGraph(Change)
    for fn in (inspect_ticket, approval, reject, apply_change, verify):
        graph.add_node(fn.__name__, fn)
    graph.add_edge(START, "inspect_ticket")
    graph.add_conditional_edges("inspect_ticket",
        lambda s: "approval" if s["status"] == "PENDING" else END)
    graph.add_conditional_edges("approval",
        lambda s: "apply_change" if s["decision"] == "approve" else "reject")
    graph.add_conditional_edges("apply_change",
        lambda s: "verify" if s["status"] == "SIMULATED" else END)
    graph.add_edge("reject", END)
    graph.add_edge("verify", END)
    return graph.compile(checkpointer=saver)


parser = argparse.ArgumentParser()
parser.add_argument("--thread", required=True)
action = parser.add_mutually_exclusive_group(required=True)
action.add_argument("--ticket")
action.add_argument("--decision", choices=["approve", "reject"])
action.add_argument("--status", action="store_true")
parser.add_argument("--simulation", choices=["recover", "fail"], default="recover")
args = parser.parse_args()
config = {"configurable": {"thread_id": args.thread}}

with SqliteSaver.from_conn_string(str(DB)) as saver:
    app = build(saver)
    saved = app.get_state(config)
    if args.status:
        print("STATUS", saved.values.get("status", "NO_THREAD"), saved.values.get("ticket_id", ""))
        for task in saved.tasks:
            for item in task.interrupts:
                print("REVIEW", item.value)
    elif args.ticket:
        if saved.values:
            raise SystemExit("STOP: thread exists. Use --status or choose a new thread.")
        result = app.invoke({"ticket_id": args.ticket, "simulation": args.simulation}, config=config)
        if result.get("__interrupt__"):
            print("PENDING", result["__interrupt__"][0].value)
        else:
            print("STATUS", result["status"])
    elif saved.next != ("approval",) or saved.values.get("status") != "PENDING":
        raise SystemExit("STOP: no pending approval for this thread.")
    else:
        result = app.invoke(Command(resume=args.decision), config=config)
        print("STATUS", result["status"])
