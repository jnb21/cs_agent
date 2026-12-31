"""Ask the customer to explain."""

from schemas import Request
from workflows.result import Outcome, WorkflowResult


def ask_details(request: Request, customer_id: str) -> WorkflowResult:
    """Used when we cannot tell what the message is about."""
    return WorkflowResult(outcome=Outcome.NEEDS_DETAILS)
