import pytest

from schemas import Intent, Request
from tickets import Ticket, save_ticket
from workflows.result import HandoffReason


def test_tickets_are_added_one_per_line(tmp_path):
    path = tmp_path / "tickets.jsonl"
    refund = Ticket(
        customer_id="cust_1",
        message="Hello,\nplease refund order 342",
        reason=HandoffReason.NO_WORKFLOW,
        request=Request(intent=Intent.REFUND, order_number="342"),
    )
    not_classified = Ticket(
        customer_id="cust_2", message="???", reason=HandoffReason.NOT_CLASSIFIED
    )

    save_ticket(refund, path)
    save_ticket(not_classified, path)

    lines = path.read_text(encoding="utf-8").splitlines()
    assert [Ticket.model_validate_json(line) for line in lines] == [
        refund,
        not_classified,
    ]


def test_ticket_that_cannot_be_saved_raises(tmp_path):
    ticket = Ticket(
        customer_id="cust_1", message="hi", reason=HandoffReason.NOT_CLASSIFIED
    )

    with pytest.raises(OSError):
        save_ticket(ticket, tmp_path / "missing_folder" / "tickets.jsonl")
