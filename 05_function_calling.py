from ops import options
from workflow import get_ticket_status, investigate

args = options(["normal", "unknown"])
ticket = "T-9999" if args.case == "unknown" else "T-1024"
question = f"What is the status of ticket {ticket}? Use the ticket tool."
print(investigate(args.live, ticket, [get_ticket_status], question, limit=1))
