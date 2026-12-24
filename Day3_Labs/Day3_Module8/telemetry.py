"""A small per-request event recorder for the synthetic lab data."""
import json
from contextvars import ContextVar
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter
from uuid import uuid4

OUT = Path(__file__).parent / "results"
current = ContextVar("trace", default=None)


class Trace:
    def __init__(self, case, ticket):
        self.id = uuid4().hex
        self.case, self.ticket = case, ticket
        self.start = perf_counter()
        self.events = []

    def add(self, event, **fields):
        self.events.append(dict(request_id=self.id, case=self.case, ticket=self.ticket,
                                time=datetime.now(timezone.utc).isoformat(),
                                elapsed_ms=round((perf_counter()-self.start)*1000, 2),
                                event=event, **fields))

    def finish(self, reason):
        models = [e for e in self.events if e["event"] == "model"]
        counts = [m.get("tokens") for m in models]
        total = sum(counts) if counts and None not in counts else None
        self.add("end", reason=reason, model_calls=len(models), tokens=total,
                 calls=sum(e["event"] == "mcp_call" for e in self.events),
                 retries=sum(e["event"] == "retry" for e in self.events))
        OUT.mkdir(exist_ok=True)
        path = OUT / (self.id + ".jsonl")
        path.write_text("".join(json.dumps(e)+"\n" for e in self.events), encoding="utf-8")


def emit(event, **fields):
    trace = current.get()
    if trace is not None:
        trace.add(event, **fields)


async def model_turn(client, messages, role):
    start = perf_counter()
    usage = {}
    ok = False
    try:
        reply = await client.ainvoke(messages)
        usage = reply.usage_metadata or {}
        ok = True
        return reply
    finally:
        emit("model", role=role, ok=ok, tokens=usage.get("total_tokens"),
             input_tokens=usage.get("input_tokens"), output_tokens=usage.get("output_tokens"),
             duration_ms=round((perf_counter()-start)*1000, 2))
