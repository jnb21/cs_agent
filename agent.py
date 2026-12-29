"""Handle a customer message from start to finish."""

import logging
from pathlib import Path

import anthropic
from pydantic import BaseModel

from classifier import ClassificationError, classify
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
) -> AgentResponse:
    """Handle everything the customer asked for and write the reply.

    customer_id comes from the login session, never from the message.
    """
    handled = classify_and_route(message, customer_id, client)
    for item in handled:
        if item.result.outcome is Outcome.NEEDS_HUMAN:
            save_ticket(make_ticket(item, message, customer_id), tickets_file)
    # After the tickets: the reply says a request was passed on, so it must be true.
    reply = write_reply(message, handled, client)
    return AgentResponse(reply=reply, handled=handled)


def classify_and_route(
    message: str, customer_id: str, client: anthropic.Anthropic
) -> list[HandledRequest]:
    """Run each request's workflow. If Claude fails, a person is needed."""
    try:
        message_result = classify(message, client)
    except (ClassificationError, anthropic.APIError):
        logger.exception("could not classify the message")
        return [HandledRequest(request=None, result=NOT_CLASSIFIED)]
    return route(message_result, customer_id)


def make_ticket(item: HandledRequest, message: str, customer_id: str) -> Ticket:
    return Ticket(
        customer_id=customer_id,
        message=message,
        reason=item.result.handoff_reason,
        request=item.request,
    )
