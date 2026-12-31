"""Tell a customer where their order is."""

from schemas import Request
from workflows.orders import find_order
from workflows.result import Outcome, WorkflowResult


def order_status(request: Request, customer_id: str) -> WorkflowResult:
    """Look up an order's status. customer_id comes from the login session."""
    if request.order_number is None:
        return WorkflowResult(outcome=Outcome.NEEDS_ORDER_NUMBER)

    order = find_order(request.order_number, customer_id)
    if order is None:
        return WorkflowResult(outcome=Outcome.NOT_FOUND)

    return WorkflowResult(outcome=Outcome.FOUND, order_status=order.status)
