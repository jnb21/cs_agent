"""Remember what each customer and our agent said."""

from datetime import datetime, timezone
from pathlib import Path

from pydantic import BaseModel, Field

# Holds customer messages, so git must ignore it.
CONVERSATIONS_FILE = Path(__file__).parent / "conversations.jsonl"


class Exchange(BaseModel):
    """One customer message and our reply to it."""

    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    customer_id: str
    message: str
    reply: str


def save_exchange(exchange: Exchange, path: Path = CONVERSATIONS_FILE) -> None:
    """Add the exchange to the file, one per line."""
    with path.open("a", encoding="utf-8") as file:
        file.write(exchange.model_dump_json() + "\n")


def load_recent(
    customer_id: str, path: Path = CONVERSATIONS_FILE, limit: int = 5
) -> list[Exchange]:
    """Return this customer's latest exchanges, oldest first.

    customer_id comes from the login session, never from the message.
    """
    if not path.exists():
        return []  # nobody has written to us yet
    with path.open(encoding="utf-8") as file:
        exchanges = [Exchange.model_validate_json(line) for line in file]
    # Filter first: the last 5 lines may all belong to other customers.
    own = [e for e in exchanges if e.customer_id == customer_id]
    return own[-limit:]
