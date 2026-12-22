from ops import options
from workflow import get_ticket_status, get_application_health, investigate


def policy(name, params, evidence, ticket):
    if name in evidence:
        return "BLOCK: duplicate read"
    if name == "get_application_health":
        target = evidence.get("get_ticket_status", {}).get("application")
        if not target or params.get("application_name") != target:
            return "BLOCK: target mismatch"
    return None


args = options(["normal", "wrong", "restart", "repeat", "budget", "unknown", "missing"])
if args.live and args.case in ("wrong", "restart", "repeat"):
    raise SystemExit("Use offline mode for scripted fault injection.")
if args.case == "missing":
    raise SystemExit("CLARIFY: supply a ticket ID.")

ticket = "T-9999" if args.case == "unknown" else "T-1024"
limit = 1 if args.case == "budget" else 2
question = f"Check ticket {ticket}, then check the affected application's health."
print(investigate(args.live, ticket, [get_ticket_status, get_application_health],
                  question, policy=policy, limit=limit, fault=args.case))
