"""Tell a customer where their order is."""

from schemas import Request
from workflows.result import Outcome, WorkflowResult

# Fake data standing in for the store's database.
ORDERS = {
    "123": {"customer_id": "cust_1", "status": "shipped"},
    "342": {"customer_id": "cust_1", "status": "delivered"},
    "500": {"customer_id": "cust_2", "status": "processing"},
}


def order_status(request: Request, customer_id: str) -> WorkflowResult:
    """Look up an order's status. customer_id comes from the login session."""
    if request.order_number is None:
        return WorkflowResult(outcome=Outcome.NEEDS_ORDER_NUMBER)

    order = ORDERS.get(request.order_number)
    # Same answer for both, so nobody can find out which order numbers are real.
    if order is None or order["customer_id"] != customer_id:
        return WorkflowResult(outcome=Outcome.NOT_FOUND)

    return WorkflowResult(outcome=Outcome.FOUND, order_status=order["status"])
