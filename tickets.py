"""Tickets tell a person what a customer still needs, and record what they decide."""

import json
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

from pydantic import BaseModel, Field

from conversations import Exchange
from schemas import Request
from workflows.result import HandoffReason, TicketStatus

# Holds customer messages, so git must ignore it.
TICKETS_FILE = Path(__file__).parent / "tickets.db"

# The index makes the database itself refuse a second open ticket for the same
# request. Tickets without an order number are never seen as duplicates, because
# SQLite treats every missing value as different.
SCHEMA = """
CREATE TABLE IF NOT EXISTS tickets (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    customer_id TEXT NOT NULL,
    message TEXT NOT NULL,
    reason TEXT NOT NULL,
    request TEXT,
    history TEXT NOT NULL,
    status TEXT NOT NULL
);
CREATE UNIQUE INDEX IF NOT EXISTS one_open_ticket_per_request ON tickets (
    customer_id, request ->> '$.intent', request ->> '$.order_number'
) WHERE status = 'open';
"""


class Ticket(BaseModel):
    """Everything a person needs to help without asking the customer again."""

    id: int | None = None  # given by the database
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    customer_id: str
    message: str  # the customer's own words
    reason: HandoffReason
    request: Request | None = None  # None when the message was not classified
    history: list[Exchange] = []  # what was said before, oldest first
    status: TicketStatus = TicketStatus.OPEN


class TicketError(Exception):
    """The decision is not possible. The text says why."""


def allowed_decisions(ticket: Ticket) -> set[TicketStatus]:
    """Return the statuses this ticket can move to. Decisions are final."""
    if ticket.status is not TicketStatus.OPEN:
        return set()
    if ticket.reason is HandoffReason.NEEDS_APPROVAL:
        return {TicketStatus.APPROVED, TicketStatus.REJECTED}
    # Nothing to approve, for example when the customer asked for a person.
    return {TicketStatus.CLOSED}


@contextmanager
def connect(path: Path) -> Iterator[sqlite3.Connection]:
    """Open the database, save the changes if all goes well, and close it."""
    db = sqlite3.connect(path)
    try:
        db.row_factory = sqlite3.Row
        db.executescript(SCHEMA)
        with db:
            yield db
    finally:
        db.close()


def save_ticket(ticket: Ticket, path: Path = TICKETS_FILE) -> bool:
    """Save the ticket. Return False if the same request is already open.

    Raises sqlite3.Error if it cannot be saved, so a lost ticket never goes
    unnoticed.
    """
    values = ticket.model_dump(mode="json", exclude={"id"})
    values["request"] = ticket.request.model_dump_json() if ticket.request else None
    values["history"] = json.dumps(values["history"])
    with connect(path) as db:
        cursor = db.execute(
            "INSERT INTO tickets (created_at, customer_id, message, reason, request,"
            " history, status) VALUES (:created_at, :customer_id, :message, :reason,"
            " :request, :history, :status) ON CONFLICT DO NOTHING",
            values,
        )
        return cursor.rowcount == 1


def load_tickets(
    path: Path = TICKETS_FILE, customer_id: str | None = None
) -> list[Ticket]:
    """Return tickets, oldest first: one customer's, or everyone's for our staff."""
    with connect(path) as db:
        rows = db.execute(
            "SELECT * FROM tickets WHERE :customer_id IS NULL"
            " OR customer_id = :customer_id ORDER BY id",
            {"customer_id": customer_id},
        ).fetchall()
    return [to_ticket(row) for row in rows]


def decide(ticket_id: int, status: TicketStatus, path: Path = TICKETS_FILE) -> Ticket:
    """Record a person's decision. Raises TicketError if it is not allowed."""
    with connect(path) as db:
        row = db.execute("SELECT * FROM tickets WHERE id = ?", (ticket_id,)).fetchone()
        if row is None:
            raise TicketError(f"there is no ticket {ticket_id}")
        ticket = to_ticket(row)
        if status not in allowed_decisions(ticket):
            raise TicketError(
                f"ticket {ticket_id} is {ticket.status.value} ({ticket.reason.value})"
                f" and cannot become {status.value}"
            )
        # Checking the status again stops two people deciding at the same time.
        cursor = db.execute(
            "UPDATE tickets SET status = ? WHERE id = ? AND status = 'open'",
            (status.value, ticket_id),
        )
        if cursor.rowcount == 0:
            raise TicketError(f"someone else just decided ticket {ticket_id}")
    return ticket.model_copy(update={"status": status})


def to_ticket(row: sqlite3.Row) -> Ticket:
    values = dict(row)
    values["request"] = json.loads(values["request"]) if values["request"] else None
    values["history"] = json.loads(values["history"])
    return Ticket.model_validate(values)
