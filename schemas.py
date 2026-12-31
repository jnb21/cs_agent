"""The contract between the model and our code.

The model fills these in from a customer message. They describe what the
customer is asking for, never who the customer is or what is allowed.
"""

from enum import Enum

from pydantic import BaseModel, ConfigDict, Field


class Intent(str, Enum):
    """What the customer wants. Decides which workflow runs.

    If the customer names an outcome (refund, replacement...), use that intent
    and put the problem in Reason.
    """

    REFUND = "refund"  # only asks for money back
    RETURN = "return"  # mentions sending the item back
    REPLACEMENT = "replacement"
    CANCEL = "cancel"
    ORDER_STATUS = "order_status"  # asks where the order is
    ORDER_NOT_RECEIVED = "order_not_received"  # says it never arrived
    ITEM_PROBLEM = "item_problem"  # broken or wrong item, no outcome named
    POLICY_QUESTION = "policy_question"
    REQUEST_STATUS = "request_status"  # asks what happened to an earlier request
    HUMAN_AGENT = "human_agent"  # asks to speak to a person
    NO_REQUEST = "no_request"  # only a greeting or a thank-you
    OTHER = "other"  # understood, but not something we handle
    UNCLEAR = "unclear"  # not understood


class Reason(str, Enum):
    """Why the customer wants it. A claim, not a verified fact."""

    BROKEN_ITEM = "broken_item"
    WRONG_ITEM = "wrong_item"
    LATE_OR_MISSING = "late_or_missing"
    NO_LONGER_NEEDED = "no_longer_needed"
    OTHER = "other"


class PolicyTopic(str, Enum):
    """Which store rule a policy question is about."""

    RETURNS = "returns"
    REFUNDS = "refunds"
    DELIVERY = "delivery"
    CANCELLATION = "cancellation"


class Request(BaseModel):
    """One thing the customer is asking for."""

    model_config = ConfigDict(extra="forbid")

    intent: Intent
    # Optional so the model is never pushed to invent a value.
    order_number: str | None = Field(default=None, min_length=1)
    reason: Reason | None = None
    policy_topic: PolicyTopic | None = None  # only for POLICY_QUESTION


class MessageResult(BaseModel):
    """Everything asked for in one message. Never empty: use UNCLEAR instead."""

    model_config = ConfigDict(extra="forbid")

    requests: list[Request] = Field(min_length=1)
