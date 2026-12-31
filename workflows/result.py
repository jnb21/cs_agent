"""Shared result types for the workflows."""

from enum import Enum

from pydantic import BaseModel


class Outcome(str, Enum):
    """How a workflow ended. These are normal results, not errors."""

    FOUND = "found"
    NOT_FOUND = "not_found"  # also used for another customer's order
    NEEDS_ORDER_NUMBER = "needs_order_number"
    NEEDS_DETAILS = "needs_details"  # we did not understand the message
    POLICY_FOUND = "policy_found"
    TOO_LATE_TO_CANCEL = "too_late_to_cancel"
    NEEDS_HUMAN = "needs_human"


class HandoffReason(str, Enum):
    """Why a person has to take over."""

    NO_WORKFLOW = "no_workflow"  # understood, but we have not built it
    NEEDS_APPROVAL = "needs_approval"  # the order is theirs, a person decides
    CUSTOMER_ASKED = "customer_asked"  # wants to speak to a person
    WORKFLOW_FAILED = "workflow_failed"  # a workflow crashed
    NOT_CLASSIFIED = "not_classified"  # Claude gave no usable result


class WorkflowResult(BaseModel):
    """What every workflow returns."""

    outcome: Outcome
    order_status: str | None = None
    policy: str | None = None  # set when outcome is POLICY_FOUND
    handoff_reason: HandoffReason | None = None  # set when outcome is NEEDS_HUMAN
