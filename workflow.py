"""Shared execution loop for Labs 7 to 9. Only local, read-only tools exist."""
import json
from google.genai import types
from ops import ROOT, RULES, generate

DATA = json.loads((ROOT / "data.json").read_text(encoding="utf-8"))


def get_ticket_status(ticket_id: str) -> dict:
    """Look up a support ticket by ID to find its status and application."""
    return DATA["tickets"].get(ticket_id, {"error": "TICKET_NOT_FOUND"})


def get_application_health(application_name: str) -> dict:
    """Read current health metrics for the application named by the ticket."""
    return DATA["health"].get(application_name, {"error": "HEALTH_UNAVAILABLE"})


def get_incident_history(application_name: str) -> dict:
    """Find a prior incident for the application named by the ticket."""
    return DATA["history"].get(application_name, {"error": "HISTORY_UNAVAILABLE"})


def investigate(live, ticket, tools, question, policy=None, limit=3, fault=None):
    registry = {fn.__name__: fn for fn in tools}
    messages = [types.UserContent(parts=[types.Part(text=question)])]
    evidence = {}
    print("USER", question)
    print("TOOLS", list(registry))
    instructions = (RULES + " Call get_ticket_status first. Use one tool per turn. "
                    "Use the returned application for later checks. Use each requested "
                    "tool once. When all requested checks are complete, answer briefly.")

    for turn in range(limit + 1):
        sample = None if live else replay(ticket, tools, evidence, fault)
        reply = generate(live, messages, sample, system_instruction=instructions,
                         tools=tools, automatic_function_calling={"disable": True})
        calls = [p.function_call for p in reply.parts if p.function_call]
        if not calls:
            if set(evidence) != set(registry):
                return "STOP: missing required evidence"
            answer = "".join(p.text for p in reply.parts if p.text and not p.thought)
            return "FINAL " + answer if answer else "STOP: empty answer"
        if len(calls) != 1:
            return "STOP: expected one tool per turn"
        if turn >= limit:
            return "STOP: tool budget reached"

        call = calls[0]
        name, params = call.name, dict(call.args or {})
        print("REQUEST", name, params)
        if name not in registry:
            return "BLOCK: unregistered tool"
        if policy:
            reason = policy(name, params, evidence, ticket)
            if reason:
                return reason
        if name in evidence or name != tools[0].__name__ and not evidence:
            return "STOP: repeated or out-of-order request"
        if name == "get_ticket_status":
            expected = {"ticket_id": ticket}
        else:
            expected = {"application_name": evidence["get_ticket_status"].get("application")}
        if params != expected or not all(expected.values()):
            return "BLOCK: invalid arguments"

        result = registry[name](**params)
        print("RESULT", result)
        if "error" in result:
            return "STOP: " + result["error"]
        evidence[name] = result
        messages.append(reply)
        response = types.FunctionResponse(name=name, id=call.id, response=result)
        messages.append(types.Content(role="tool", parts=[types.Part(function_response=response)]))
    return "STOP: execution limit"


def replay(ticket, tools, evidence, fault):
    """Produce scripted model turns only. Python still executes the actual tools."""
    if len(evidence) == len(tools):
        record = evidence["get_ticket_status"]
        answer = f"{ticket} is {record['status']} for {record['application']}."
        if "get_application_health" in evidence:
            health = evidence["get_application_health"]
            answer += f" {health['health']}, HTTP {health['http']}."
        if "get_incident_history" in evidence:
            answer += " Previous incident: " + str(evidence["get_incident_history"]["previous"])
        return types.ModelContent(parts=[types.Part(text=answer)])
    name = tools[len(evidence)].__name__
    params = {"ticket_id": ticket}
    if evidence:
        params = {"application_name": evidence["get_ticket_status"]["application"]}
        if fault == "wrong":
            params["application_name"] = "orders-api"
        if fault == "restart":
            name = "restart_application"
        if fault == "repeat":
            name, params = "get_ticket_status", {"ticket_id": ticket}
    return types.ModelContent(parts=[types.Part.from_function_call(name=name, args=params)])
