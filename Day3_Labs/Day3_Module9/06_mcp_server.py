"""Lab 15. Local read-only server. Keep stdout for MCP messages."""
from typing import Annotated, Any
from pydantic import Field
from mcp.server.fastmcp import FastMCP
from ticket_tools import DATA, get_ticket_status as lookup

mcp = FastMCP("IT Operations", log_level="ERROR")
Ticket = Annotated[str, Field(pattern=r"^T-[0-9]{4}$")]
Service = Annotated[str, Field(pattern=r"^[a-z][a-z0-9-]{0,39}$")]


@mcp.tool()
def get_ticket_status(ticket_id: Ticket) -> dict[str, Any]:
    """Return the ticket's status, priority and application by ticket ID."""
    return lookup(ticket_id)


@mcp.tool()
def get_application_health(application_name: Service) -> dict[str, Any]:
    """Read health, HTTP status, CPU and replicas for the named application."""
    return DATA["health"].get(application_name, {"error": "HEALTH_UNAVAILABLE"})


@mcp.tool()
def get_incident_history(application_name: Service) -> dict[str, Any]:
    """Return the previous incident for the named application, if any."""
    return DATA["history"].get(application_name, {"error": "HISTORY_UNAVAILABLE"})


@mcp.resource("ops://runbooks/http-503")
def runbook() -> str:
    return ("HTTP 503: check available replicas and recent logs. "
            "Do not infer a root cause from one metric. Escalate before changes.")


@mcp.prompt()
def incident_brief(ticket_id: str) -> str:
    return (f"Summarise {ticket_id} using verified records. "
            "Separate current observations from previous incidents.")


if __name__ == "__main__":
    mcp.run(transport="stdio")
