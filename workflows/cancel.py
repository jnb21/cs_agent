"""Handle a request to cancel an order."""

from datetime import datetime, timedelta, timezone

from schemas import Request
from workflows.order_review import order_review
from workflows.orders import Order, find_order
from workflows.result import Outcome, WorkflowResult

# Orders are not prepared before this. POLICIES tells customers the same number.
CANCEL_WINDOW = timedelta(hours=24)
ALREADY_SENT = {"shipped", "delivered"}


def cancel(request: Request, customer_id: str) -> WorkflowResult:
    """Say so if it is too late. Otherwise a person decides."""
    if request.order_number is not None:
        order = find_order(request.order_number, customer_id)
        if order is not None and is_too_late(order):
            return WorkflowResult(
                outcome=Outcome.TOO_LATE_TO_CANCEL, order_status=order.status
            )
    return order_review(request, customer_id)


def is_too_late(order: Order) -> bool:
    age = datetime.now(timezone.utc) - order.ordered_at
    return order.status in ALREADY_SENT or age > CANCEL_WINDOW
