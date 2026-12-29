"""Send each classified request to the workflow that handles it."""

import logging

from schemas import Intent, MessageResult
from workflows import Outcome, WorkflowResult, human_handoff, order_status

logger = logging.getLogger(__name__)

# Intents missing from here go to human_handoff.
WORKFLOWS = {
    Intent.ORDER_STATUS: order_status,
}


def route(message_result: MessageResult, customer_id: str) -> list[WorkflowResult]:
    """Return one result per request, in the same order.

    customer_id comes from the login session, never from the message.
    """
    results = []
    for request in message_result.requests:
        workflow = WORKFLOWS.get(request.intent, human_handoff)
        try:
            results.append(workflow(request, customer_id))
        except Exception:
            # One broken workflow must not stop the customer's other requests.
            logger.exception("workflow failed for intent %s", request.intent.value)
            results.append(WorkflowResult(outcome=Outcome.NEEDS_HUMAN))
    return results
