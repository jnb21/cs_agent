"""Shared result types for the workflows."""

from enum import Enum

from pydantic import BaseModel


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
