"""Handle a customer message from start to finish."""

import logging

import anthropic

from classifier import ClassificationError, classify
from router import route
from workflows import Outcome, WorkflowResult

logger = logging.getLogger(__name__)


def handle_message(
    message: str, customer_id: str, client: anthropic.Anthropic
) -> list[WorkflowResult]:
    """Return one result for each thing the customer asked for.

    customer_id comes from the login session, never from the message.
    """
    try:
        message_result = classify(message, client)
    except (ClassificationError, anthropic.APIError):
        logger.exception("could not classify the message")
        return [WorkflowResult(outcome=Outcome.NEEDS_HUMAN)]
    return route(message_result, customer_id)
