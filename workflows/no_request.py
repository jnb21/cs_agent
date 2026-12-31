"""Answer a greeting or a thank-you."""

from schemas import Request
from workflows.result import Outcome, WorkflowResult


def no_request(request: Request, customer_id: str) -> WorkflowResult:
    """Used when the customer asks for nothing, so no person is needed."""
    return WorkflowResult(outcome=Outcome.NO_REQUEST)
