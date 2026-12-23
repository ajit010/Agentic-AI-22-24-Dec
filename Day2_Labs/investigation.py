"""The Lab 12 graph. Labs 13 and 14 reuse investigate() as a single operation."""
from typing import TypedDict
from langgraph.graph import START, END, StateGraph
from ticket_tools import DATA, get_ticket_status


class State(TypedDict, total=False):
    ticket_id: str
    ticket: dict
    health: dict
    history: dict
    summary: str


def lookup(state):
    return {"ticket": get_ticket_status(state["ticket_id"])}


def check_health(state):
    app = state["ticket"]["application"]
    return {"health": DATA["health"].get(app, {"error": "HEALTH_UNAVAILABLE"})}


def read_history(state):
    app = state["ticket"]["application"]
    return {"history": DATA["history"].get(app, {"error": "HISTORY_UNAVAILABLE"})}


def summarise(state):
    ticket = state["ticket"]
    if "error" in ticket:
        return {"summary": ticket["error"]}
    health = state["health"]
    if "error" in health:
        return {"summary": health["error"]}
    text = (f"{state['ticket_id']} {ticket['status']} | {ticket['application']} "
            f"{health['health']} | HTTP {health['http']} | CPU {health['cpu']}%")
    if "history" in state:
        history = state["history"]
        prior = history.get("error") or history.get("previous") or "none"
        text += f" | Previous: {prior}"
    return {"summary": text}


def after_ticket(state):
    return "summary" if "error" in state["ticket"] else "health_check"


def after_health(state):
    return "history_check" if state["health"].get("health") == "UNHEALTHY" else "summary"


def build():
    graph = StateGraph(State)
    graph.add_node("lookup", lookup)
    graph.add_node("health_check", check_health)
    graph.add_node("history_check", read_history)
    graph.add_node("summary", summarise)
    graph.add_edge(START, "lookup")
    graph.add_conditional_edges("lookup", after_ticket, ["health_check", "summary"])
    graph.add_conditional_edges("health_check", after_health, ["history_check", "summary"])
    graph.add_edge("history_check", "summary")
    graph.add_edge("summary", END)
    return graph.compile()


app = build()


def investigate(ticket_id):
    return app.invoke({"ticket_id": ticket_id})
