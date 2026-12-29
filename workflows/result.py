"""Shared result types for the workflows."""

from enum import Enum

from pydantic import BaseModel


class Outcome(str, Enum):
    """How a workflow ended. These are normal results, not errors."""

    FOUND = "found"
    NOT_FOUND = "not_found"  # also used for another customer's order
    NEEDS_ORDER_NUMBER = "needs_order_number"
    NEEDS_HUMAN = "needs_human"


class HandoffReason(str, Enum):
    """Why a person has to take over."""

    NO_WORKFLOW = "no_workflow"  # understood, but we have not built it
    WORKFLOW_FAILED = "workflow_failed"  # a workflow crashed
    NOT_CLASSIFIED = "not_classified"  # Claude gave no usable result


class WorkflowResult(BaseModel):
    """What every workflow returns."""

    outcome: Outcome
    order_status: str | None = None
    handoff_reason: HandoffReason | None = None  # set when outcome is NEEDS_HUMAN
