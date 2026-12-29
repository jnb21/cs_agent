"""Send each classified request to the workflow that handles it."""

import logging

from pydantic import BaseModel

from schemas import Intent, MessageResult, Request
from workflows.human_handoff import human_handoff
from workflows.order_status import order_status
from workflows.result import HandoffReason, Outcome, WorkflowResult

logger = logging.getLogger(__name__)

# Intents missing from here go to human_handoff.
WORKFLOWS = {
    Intent.ORDER_STATUS: order_status,
}


class HandledRequest(BaseModel):
    """A request together with what happened to it."""

    request: Request | None  # None when the message could not be classified
    result: WorkflowResult


def route(message_result: MessageResult, customer_id: str) -> list[HandledRequest]:
    """Handle each request, keeping the order the customer used.

    customer_id comes from the login session, never from the message.
    """
    handled = []
    for request in message_result.requests:
        workflow = WORKFLOWS.get(request.intent, human_handoff)
        try:
            result = workflow(request, customer_id)
        except Exception:
            # One broken workflow must not stop the customer's other requests.
            logger.exception("workflow failed for intent %s", request.intent.value)
            result = WorkflowResult(
                outcome=Outcome.NEEDS_HUMAN,
                handoff_reason=HandoffReason.WORKFLOW_FAILED,
            )
        handled.append(HandledRequest(request=request, result=result))
    return handled
