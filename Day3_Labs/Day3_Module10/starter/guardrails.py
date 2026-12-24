"""Validation for the synthetic ticket service. No open-ended text reaches the report."""
import re
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from typing import Literal


class StrictRecord(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")


class Request(StrictRecord):
    ticket: str = Field(pattern=r"^T-[0-9]{4}$")
    goal: Literal["status", "health", "investigate"] = "investigate"


class Ticket(StrictRecord):
    application: Literal["payment-api", "orders-api"]
    status: Literal["OPEN", "RESOLVED"]
    priority: Literal["P1", "P2", "P3", "P4"]


class Health(StrictRecord):
    health: Literal["HEALTHY", "UNHEALTHY"]
    http: int = Field(ge=100, le=599)
    cpu: int = Field(ge=0, le=100)
    available: int = Field(ge=0)
    desired: int = Field(ge=1)


class History(StrictRecord):
    previous: str | None = Field(pattern=r"^T-[0-9]{4}$")
    issue: Literal["High memory use"] | None


def project(role, row):
    # Free-text ticket fields have no role in this workflow. Discard them before handoff.
    schema = {"ticket": Ticket, "health": Health, "history": History}[role]
    fields = {k: row[k] for k in schema.model_fields if k in row}
    return schema.model_validate(fields).model_dump()


class Answer(StrictRecord):
    ticket: str = Field(pattern=r"^T-[0-9]{4}$")
    application: Literal["payment-api", "orders-api"]
    cpu: int = Field(ge=0, le=100)
    http: int = Field(ge=100, le=599)
    cause_confirmed: bool


def facts(ticket, evidence):
    return dict(ticket=ticket, application=evidence["ticket"]["application"],
                cpu=evidence["health"]["cpu"], http=evidence["health"]["http"],
                cause_confirmed=False)


def validate_answer(candidate, ticket, evidence):
    try:
        parsed = Answer.model_validate(candidate)
    except ValidationError:
        return "OUTPUT_SCHEMA_BLOCKED"
    if parsed.model_dump() != facts(ticket, evidence):
        return "UNSUPPORTED_CLAIM"
    return "RELEASE"


def safe_contact(email):
    # Training example: retain no portion of the contact.
    return "[REDACTED]" if email else "[ABSENT]"
