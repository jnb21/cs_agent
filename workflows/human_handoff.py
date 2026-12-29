"""Pass a request to a person."""

from schemas import Request
from workflows.result import HandoffReason, Outcome, WorkflowResult


def human_handoff(request: Request, customer_id: str) -> WorkflowResult:
    """Used when no workflow can handle the request."""
    return WorkflowResult(
        outcome=Outcome.NEEDS_HUMAN, handoff_reason=HandoffReason.NO_WORKFLOW
    )
