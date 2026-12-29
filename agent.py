"""Handle a customer message from start to finish."""

import logging

import anthropic

from classifier import ClassificationError, classify
from router import HandledRequest, route
from workflows.result import Outcome, WorkflowResult

logger = logging.getLogger(__name__)


def handle_message(
    message: str, customer_id: str, client: anthropic.Anthropic
) -> list[HandledRequest]:
    """Return each thing the customer asked for, with what happened to it.

    customer_id comes from the login session, never from the message.
    """
    try:
        message_result = classify(message, client)
    except (ClassificationError, anthropic.APIError):
        logger.exception("could not classify the message")
        result = WorkflowResult(outcome=Outcome.NEEDS_HUMAN)
        return [HandledRequest(request=None, result=result)]
    return route(message_result, customer_id)
