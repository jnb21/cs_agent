"""Tell a customer what happened to something they asked for earlier."""

from pathlib import Path

from schemas import Request
from tickets import load_tickets
from workflows.result import Outcome, TicketSummary, WorkflowResult

MAX_TICKETS = 3  # the latest ones are what customers ask about


def request_status(
    request: Request, customer_id: str, tickets_file: Path
) -> WorkflowResult:
    """Look up the customer's own tickets, for one order if they name it."""
    summaries = [
        TicketSummary(
            status=ticket.status,
            intent=ticket.request.intent if ticket.request else None,
            order_number=ticket.request.order_number if ticket.request else None,
        )
        for ticket in load_tickets(tickets_file, customer_id)
    ]
    if request.order_number is not None:
        summaries = [s for s in summaries if s.order_number == request.order_number]
    if not summaries:
        return WorkflowResult(outcome=Outcome.NO_EARLIER_REQUEST)
    return WorkflowResult(
        outcome=Outcome.REQUEST_STATUS, tickets=summaries[-MAX_TICKETS:]
    )
