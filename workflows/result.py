"""Shared result types for the workflows."""

from enum import Enum

from pydantic import BaseModel

from schemas import Intent


class Outcome(str, Enum):
    """How a workflow ended. These are normal results, not errors."""

    FOUND = "found"
    NOT_FOUND = "not_found"  # also used for another customer's order
    NEEDS_ORDER_NUMBER = "needs_order_number"
    NEEDS_DETAILS = "needs_details"  # we did not understand the message
    POLICY_FOUND = "policy_found"
    TOO_LATE_TO_CANCEL = "too_late_to_cancel"
    REQUEST_STATUS = "request_status"
    NO_EARLIER_REQUEST = "no_earlier_request"
    NO_REQUEST = "no_request"
    NEEDS_HUMAN = "needs_human"
    ALREADY_OPEN = "already_open"  # a person already has this same request


class HandoffReason(str, Enum):
    """Why a person has to take over."""

    NO_WORKFLOW = "no_workflow"  # understood, but we have not built it
    NEEDS_APPROVAL = "needs_approval"  # the order is theirs, a person decides
    CUSTOMER_ASKED = "customer_asked"  # wants to speak to a person
    WORKFLOW_FAILED = "workflow_failed"  # a workflow crashed
    NOT_CLASSIFIED = "not_classified"  # Claude gave no usable result


class TicketStatus(str, Enum):
    """Where a ticket stands. Only a person moves it on from OPEN."""

    OPEN = "open"
    APPROVED = "approved"
    REJECTED = "rejected"
    CLOSED = "closed"  # dealt with, there was nothing to approve


class TicketSummary(BaseModel):
    """The part of a ticket a customer may hear about."""

    status: TicketStatus
    intent: Intent | None = None  # None when the message was not classified
    order_number: str | None = None


class WorkflowResult(BaseModel):
    """What every workflow returns."""

    outcome: Outcome
    order_status: str | None = None
    policy: str | None = None  # set when outcome is POLICY_FOUND
    tickets: list[TicketSummary] = []  # set when outcome is REQUEST_STATUS
    handoff_reason: HandoffReason | None = None  # set when outcome is NEEDS_HUMAN
