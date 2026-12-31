"""Handle a customer message from start to finish."""

import logging
from collections.abc import Sequence
from pathlib import Path

import anthropic
from pydantic import BaseModel

from classifier import ClassificationError, classify
from conversations import CONVERSATIONS_FILE, Exchange, load_recent, save_exchange
from reply import write_reply
from router import HandledRequest, route
from tickets import TICKETS_FILE, Ticket, save_ticket
from workflows.result import HandoffReason, Outcome, WorkflowResult

logger = logging.getLogger(__name__)

NOT_CLASSIFIED = WorkflowResult(
    outcome=Outcome.NEEDS_HUMAN, handoff_reason=HandoffReason.NOT_CLASSIFIED
)


class AgentResponse(BaseModel):
    """The answer to one customer message."""

    reply: str  # what the customer reads
    handled: list[HandledRequest]  # what our system did, for our eyes only


def handle_message(
    message: str,
    customer_id: str,
    client: anthropic.Anthropic,
    tickets_file: Path = TICKETS_FILE,
    conversations_file: Path = CONVERSATIONS_FILE,
) -> AgentResponse:
    """Handle everything the customer asked for and write the reply.

    customer_id comes from the login session, never from the message.
    """
    history = load_history(customer_id, conversations_file)
    handled = classify_and_route(message, customer_id, client, history, tickets_file)
    for item in handled:
        if item.result.outcome is Outcome.NEEDS_HUMAN:
            ticket = make_ticket(item, message, customer_id, history)
            if not save_ticket(ticket, tickets_file):
                item.result = WorkflowResult(outcome=Outcome.ALREADY_OPEN)
    # After the tickets: the reply says a request was passed on, so it must be true.
    reply = write_reply(message, handled, client)
    remember(
        Exchange(customer_id=customer_id, message=message, reply=reply),
        conversations_file,
    )
    return AgentResponse(reply=reply, handled=handled)


def load_history(customer_id: str, path: Path) -> list[Exchange]:
    """Return recent exchanges, or none if the file cannot be read."""
    try:
        return load_recent(customer_id, path)
    except (OSError, ValueError) as error:
        # Only the type: pydantic's error text can quote the customer's message.
        logger.error("could not load the conversation (%s)", type(error).__name__)
        return []


def remember(exchange: Exchange, path: Path) -> None:
    """Save the exchange. The customer still gets their reply if this fails."""
    try:
        save_exchange(exchange, path)
    except OSError:
        logger.exception("could not save the conversation")


def classify_and_route(
    message: str,
    customer_id: str,
    client: anthropic.Anthropic,
    history: Sequence[Exchange],
    tickets_file: Path,
) -> list[HandledRequest]:
    """Run each request's workflow. If Claude fails, a person is needed."""
    try:
        message_result = classify(message, client, history)
    except (ClassificationError, anthropic.APIError):
        logger.exception("could not classify the message")
        return [HandledRequest(request=None, result=NOT_CLASSIFIED)]
    return route(message_result, customer_id, tickets_file)


def make_ticket(
    item: HandledRequest, message: str, customer_id: str, history: Sequence[Exchange]
) -> Ticket:
    return Ticket(
        customer_id=customer_id,
        message=message,
        reason=item.result.handoff_reason,
        request=item.request,
        history=list(history),
    )
