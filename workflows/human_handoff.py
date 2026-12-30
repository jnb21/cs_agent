"""Pass a request to a person."""

from schemas import Intent, Request
from workflows.result import HandoffReason, Outcome, WorkflowResult


def human_handoff(request: Request, customer_id: str) -> WorkflowResult:
    """Used when the customer asks for a person, or no workflow fits."""
    if request.intent is Intent.HUMAN_AGENT:
        reason = HandoffReason.CUSTOMER_ASKED
    else:
        reason = HandoffReason.NO_WORKFLOW
    return WorkflowResult(outcome=Outcome.NEEDS_HUMAN, handoff_reason=reason)
