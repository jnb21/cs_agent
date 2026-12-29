"""Tickets tell a person what a customer still needs."""

from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from pydantic import BaseModel, Field

from schemas import Request
from workflows.result import HandoffReason

# Holds customer messages, so git must ignore it.
TICKETS_FILE = Path(__file__).parent / "tickets.jsonl"


class Ticket(BaseModel):
    """Everything a person needs to help without asking the customer again."""

    id: str = Field(default_factory=lambda: str(uuid4()))
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    customer_id: str
    message: str  # the customer's own words
    reason: HandoffReason
    request: Request | None = None  # None when the message was not classified


def save_ticket(ticket: Ticket, path: Path = TICKETS_FILE) -> None:
    """Add the ticket to the file, one per line.

    Raises OSError if it cannot be saved, so a lost ticket never goes unnoticed.
    """
    with path.open("a", encoding="utf-8") as file:
        file.write(ticket.model_dump_json() + "\n")
