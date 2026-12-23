"""Day 2, Lab 10. Run one read-only investigation per process."""
import argparse
import asyncio
import os
import re
from pathlib import Path

from dotenv import load_dotenv
from google.adk.agents import Agent
from google.adk.agents.run_config import RunConfig
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from offline_model import OfflineModel
from ticket_tools import get_ticket_status

APP = "day2_helpdesk"
USER = "learner"
RULES = (
    "You are a read-only service desk assistant. Call get_ticket_status exactly "
    "once for the user's ticket. Use only the tool result. Include the ticket ID, "
    "status, priority and application. For a missing record, report TICKET_NOT_FOUND. "
    "Do not infer service health or claim that a change was made."
)


def select_model(live):
    if not live:
        return OfflineModel()
    load_dotenv(Path(__file__).with_name(".env"))
    key = os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY")
    if not key:
        raise SystemExit("Missing API key. Set GOOGLE_API_KEY in .env or omit --live.")
    os.environ["GOOGLE_API_KEY"] = key
    os.environ["GOOGLE_GENAI_USE_VERTEXAI"] = "FALSE"
    return os.getenv("GEMINI_MODEL") or "gemini-3.1-flash-lite"


async def investigate(ticket, live):
    question = f"What is the status of ticket {ticket}?"
    model = select_model(live)
    print("MODE", model if live else "OFFLINE (scripted model, real ADK)")
    print("USER", question)

    # Refuse a different target or repeated lookup before the tool runs.
    attempted = False

    def guard(tool, args, tool_context):
        nonlocal attempted
        if attempted or tool.name != "get_ticket_status" or args != {"ticket_id": ticket}:
            return {"error": "BLOCKED"}
        attempted = True
        return None

    agent = Agent(name="ticket_agent", model=model, instruction=RULES,
                  tools=[get_ticket_status], before_tool_callback=guard)

    sessions = InMemorySessionService()
    session = await sessions.create_session(app_name=APP, user_id=USER)
    runner = Runner(agent=agent, app_name=APP, session_service=sessions)
    message = types.Content(role="user", parts=[types.Part(text=question)])

    result = None
    final = ""
    async for event in runner.run_async(
        user_id=USER, session_id=session.id, new_message=message,
        run_config=RunConfig(max_llm_calls=2)
    ):
        if event.error_code:
            raise SystemExit(f"ADK error: {event.error_code}")
        for call in event.get_function_calls():
            print("REQUEST", call.name, call.args)
        for response in event.get_function_responses():
            result = response.response
            print("RESULT", result)
            if result.get("error") == "BLOCKED":
                raise SystemExit("STOP: blocked tool request.")
        if event.is_final_response() and event.content:
            final = "".join(p.text for p in event.content.parts or [] if p.text and not p.thought)

    if not result or not final:
        raise SystemExit("STOP: expected tool evidence and a final answer.")
    print("FINAL", final)
    saved = await sessions.get_session(app_name=APP, user_id=USER, session_id=session.id)
    print("SESSION", len(saved.events), "events in memory")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--ticket", default="T-1024")
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args()
    if not re.fullmatch(r"T-[0-9]{4}", args.ticket):
        raise SystemExit("Invalid ticket. Use T- followed by four digits.")
    try:
        asyncio.run(investigate(args.ticket, args.live))
    except Exception as exc:
        raise SystemExit(f"Stopped: {type(exc).__name__} {getattr(exc, 'code', '')}. "
                         "Check credentials, model access, quota and connectivity. "
                         "Omit --live for the offline path.") from None
