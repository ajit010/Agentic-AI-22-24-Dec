"""The read-only ticket lookup from Day 1, with no model dependencies."""
import json
from pathlib import Path

DATA = json.loads(Path(__file__).with_name("data.json").read_text(encoding="utf-8"))


def get_ticket_status(ticket_id: str) -> dict:
    """Look up a support ticket by ID to find its status and application."""
    return DATA["tickets"].get(ticket_id, {"error": "TICKET_NOT_FOUND"})
