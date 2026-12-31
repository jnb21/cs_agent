"""Check the order, then let a person decide."""

from schemas import Request
from workflows.orders import find_order
from workflows.result import HandoffReason, Outcome, WorkflowResult


def order_review(request: Request, customer_id: str) -> WorkflowResult:
    """Used for refunds, returns, replacements and problems with an order.

    These cost the store money, so the agent never approves them itself.
    """
    if request.order_number is None:
        return WorkflowResult(outcome=Outcome.NEEDS_ORDER_NUMBER)

    if find_order(request.order_number, customer_id) is None:
        return WorkflowResult(outcome=Outcome.NOT_FOUND)

    return WorkflowResult(
        outcome=Outcome.NEEDS_HUMAN, handoff_reason=HandoffReason.NEEDS_APPROVAL
    )
