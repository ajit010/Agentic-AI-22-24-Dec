"""Role-specific prompts and model adapters. No infrastructure writes."""
import json
from telemetry import model_turn
import os
from pathlib import Path
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import SystemMessage, HumanMessage

TOOLS = {
    "ticket": "get_ticket_status",
    "health": "get_application_health",
    "history": "get_incident_history",
}
ROLES = {
    "ticket": "You are the ticket specialist. Retrieve the exact incident ID provided.",
    "health": "You are the application specialist. Retrieve current metrics for the named service.",
    "history": "You are the history specialist. Retrieve only the previous incident for this service.",
}
REQUESTS = {
    "status": "Give only the ticket status and priority.",
    "health": "Check the ticket and current application health.",
    "investigate": "Investigate the ticket and service health. If unhealthy, look up history.",
}
PLANS = {
    "status": ["ticket"],
    "health": ["ticket", "health"],
    "investigate": ["ticket", "health", "history"],
}


def live_model():
    load_dotenv(Path(__file__).with_name(".env"))
    key = os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY")
    if not key:
        raise SystemExit("Missing key. Configure .env or omit --live.")
    return ChatGoogleGenerativeAI(
        model=os.getenv("GEMINI_MODEL") or "gemini-3.1-flash-lite",
        api_key=key, vertexai=False, timeout=30, max_retries=0)


async def propose_plan(model, goal, question):
    if model is None:
        return PLANS[goal].copy()
    instructions = (
        'You supervise read-only investigations. Return JSON only, e.g. {"steps":["ticket"]}. '
        'Always start with ticket. Add health for a health check. Add history last ONLY '
        'if prior incidents are requested, even conditionally. No other keys or steps.')
    planner = model.bind(response_mime_type="application/json")
    result = await model_turn(planner, [SystemMessage(content=instructions), HumanMessage(content=question)], "planner")
    return json.loads(result.text)["steps"]


async def propose_call(model, role, definition, expected):
    if model is None:
        return TOOLS[role], expected.copy()
    # Each specialist sees just its own tool and a single verified target.
    declaration = {"type": "function", "function": {
        "name": definition.name, "description": definition.description,
        "parameters": definition.inputSchema}}
    specialist = model.bind_tools([declaration])
    reply = await model_turn(specialist, [
        SystemMessage(content=ROLES[role] + " Call the supplied tool exactly once."),
        HumanMessage(content=json.dumps(expected))], role)
    if reply.invalid_tool_calls or len(reply.tool_calls) != 1:
        raise ValueError("Expected one tool request")
    call = reply.tool_calls[0]
    return call["name"], call["args"]
