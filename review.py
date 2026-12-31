"""Let a person look at tickets and decide. For staff, never for customers.

Try it: python review.py list
        python review.py approve 1
"""

import argparse
import sys

from tickets import Ticket, TicketError, allowed_decisions, decide, load_tickets
from workflows.result import TicketStatus

DECISIONS = {
    "approve": TicketStatus.APPROVED,
    "reject": TicketStatus.REJECTED,
    "close": TicketStatus.CLOSED,
}


def describe(ticket: Ticket) -> str:
    """Show the whole ticket.

    !r keeps a customer's text on one line and makes control characters
    harmless, so a message cannot fake a ticket or change the terminal.
    """
    lines = [
        f"#{ticket.id} {ticket.status.value}, {ticket.reason.value},"
        f" customer {ticket.customer_id}"
    ]
    if ticket.request:
        fields = ticket.request.model_dump(mode="json", exclude_none=True)
        details = ", ".join(f"{name}={value!r}" for name, value in fields.items())
        lines.append(f"  request: {details}")
    for exchange in ticket.history:
        lines.append(f"  earlier: {exchange.message!r}")
        lines.append(f"    reply: {exchange.reply!r}")
    lines.append(f"  message: {ticket.message!r}")
    allowed = allowed_decisions(ticket)
    commands = [name for name, status in DECISIONS.items() if status in allowed]
    if commands:
        lines.append(f"  you can: {', '.join(commands)}")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Review customer tickets.")
    commands = parser.add_subparsers(dest="command", required=True)
    listing = commands.add_parser("list", help="show open tickets")
    listing.add_argument("--all", action="store_true", help="also show decided ones")
    for name in DECISIONS:
        command = commands.add_parser(name, help=f"{name} a ticket")
        command.add_argument("ticket_id", type=int)
    args = parser.parse_args()

    if args.command == "list":
        tickets = load_tickets()
        if not args.all:
            tickets = [t for t in tickets if t.status is TicketStatus.OPEN]
        print("\n\n".join(map(describe, tickets)) or "No tickets.")
        return
    try:
        ticket = decide(args.ticket_id, DECISIONS[args.command])
    except TicketError as error:
        sys.exit(f"Not done: {error}.")
    print(f"Ticket {ticket.id} is now {ticket.status.value}.")


if __name__ == "__main__":
    main()
