"""Workflows that handle a classified customer request."""

from enum import Enum

from pydantic import BaseModel

from schemas import Request

# Fake data standing in for the store's database.
ORDERS = {
    "123": {"customer_id": "cust_1", "status": "shipped"},
    "342": {"customer_id": "cust_1", "status": "delivered"},
    "500": {"customer_id": "cust_2", "status": "processing"},
}


class Outcome(str, Enum):
    """How a workflow ended. These are normal results, not errors."""

    FOUND = "found"
    NOT_FOUND = "not_found"  # also used for another customer's order
    NEEDS_ORDER_NUMBER = "needs_order_number"
    NEEDS_HUMAN = "needs_human"


class WorkflowResult(BaseModel):
    """What every workflow returns."""

    outcome: Outcome
    order_status: str | None = None


def order_status(request: Request, customer_id: str) -> WorkflowResult:
    """Look up an order's status. customer_id comes from the login session."""
    if request.order_number is None:
        return WorkflowResult(outcome=Outcome.NEEDS_ORDER_NUMBER)

    order = ORDERS.get(request.order_number)
    # Same answer for both, so nobody can find out which order numbers are real.
    if order is None or order["customer_id"] != customer_id:
        return WorkflowResult(outcome=Outcome.NOT_FOUND)

    return WorkflowResult(outcome=Outcome.FOUND, order_status=order["status"])


def human_handoff(request: Request, customer_id: str) -> WorkflowResult:
    """Used when no workflow can handle the request."""
    return WorkflowResult(outcome=Outcome.NEEDS_HUMAN)
