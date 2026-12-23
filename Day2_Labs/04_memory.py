"""Lab 13. Save a ticket snapshot, then answer follow-ups in separate processes."""
import argparse
from pathlib import Path
from typing import TypedDict

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import START, END, StateGraph
from investigation import investigate

DB = Path(__file__).with_name("memory.sqlite")


class Conversation(TypedDict, total=False):
    snapshot: dict
    question: str
    answer: str


def answer(state):
    saved = state.get("snapshot", {})
    if not saved:
        return {"answer": "NO_CONTEXT: start an investigation in this thread."}
    if "error" in saved["ticket"]:
        return {"answer": f"{saved['ticket_id']}: TICKET_NOT_FOUND"}
    health = saved.get("health", {})
    replies = {
        "summary": saved["summary"],
        "application": saved["ticket"]["application"],
        "cpu": f"{health['cpu']}%" if "cpu" in health else "HEALTH_UNAVAILABLE",
    }
    return {"answer": replies[state["question"]]}


parser = argparse.ArgumentParser()
parser.add_argument("--thread", required=True)
request = parser.add_mutually_exclusive_group(required=True)
request.add_argument("--ticket")
request.add_argument("--ask", choices=["summary", "application", "cpu"])
args = parser.parse_args()

config = {"configurable": {"thread_id": args.thread}}
update = {"question": args.ask or "summary"}
if args.ticket:
    update["snapshot"] = investigate(args.ticket)

graph = StateGraph(Conversation)
graph.add_node("answer", answer)
graph.add_edge(START, "answer")
graph.add_edge("answer", END)
with SqliteSaver.from_conn_string(str(DB)) as saver:
    chat = graph.compile(checkpointer=saver)
    final = chat.invoke(update, config=config)
    print("THREAD", args.thread, "|", final["answer"])
