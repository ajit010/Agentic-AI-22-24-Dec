from ops import options
from workflow import (get_ticket_status, get_application_health,
                      get_incident_history, investigate)

args = options(["health", "history", "healthy"])
ticket = "T-1025" if args.case == "healthy" else "T-1024"
tools = [get_ticket_status, get_application_health]
question = f"Check ticket {ticket}, then check the affected application's health."
if args.case == "history":
    tools.append(get_incident_history)
    question += " Finally look up its incident history."
print(investigate(args.live, ticket, tools, question, limit=len(tools)))
