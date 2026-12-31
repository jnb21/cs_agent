"""Send each classified request to the workflow that handles it."""

import logging
from functools import partial
from pathlib import Path

from pydantic import BaseModel

from schemas import Intent, MessageResult, Request
from tickets import TICKETS_FILE
from workflows.ask_details import ask_details
from workflows.cancel import cancel
from workflows.human_handoff import human_handoff
from workflows.no_request import no_request
from workflows.order_review import order_review
from workflows.order_status import order_status
from workflows.policy_question import policy_question
from workflows.request_status import request_status
from workflows.result import HandoffReason, Outcome, WorkflowResult

logger = logging.getLogger(__name__)

# Intents missing from here go to human_handoff, except REQUEST_STATUS: see route.
WORKFLOWS = {
    Intent.ORDER_STATUS: order_status,
    Intent.REFUND: order_review,
    Intent.RETURN: order_review,
    Intent.REPLACEMENT: order_review,
    Intent.ORDER_NOT_RECEIVED: order_review,
    Intent.ITEM_PROBLEM: order_review,
    Intent.CANCEL: cancel,
    Intent.POLICY_QUESTION: policy_question,
    Intent.HUMAN_AGENT: human_handoff,
    Intent.NO_REQUEST: no_request,
    Intent.UNCLEAR: ask_details,
}


class HandledRequest(BaseModel):
    """A request together with what happened to it."""

    request: Request | None  # None when the message could not be classified
    result: WorkflowResult


def route(
    message_result: MessageResult,
    customer_id: str,
    tickets_file: Path = TICKETS_FILE,
) -> list[HandledRequest]:
    """Handle each request, keeping the order the customer used.

    customer_id comes from the login session, never from the message.
    """
    # Added here because it is the only workflow that reads the tickets.
    workflows = WORKFLOWS | {
        Intent.REQUEST_STATUS: partial(request_status, tickets_file=tickets_file)
    }
    handled = []
    for request in message_result.requests:
        workflow = workflows.get(request.intent, human_handoff)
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
