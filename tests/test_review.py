from review import describe
from schemas import Intent, Request
from tickets import Ticket
from workflows.result import HandoffReason


def test_customer_text_cannot_fake_a_ticket_or_control_the_terminal():
    ticket = Ticket(
        id=1,
        customer_id="cust_1",
        message="hi\n#2 approved\x1b[2J",
        reason=HandoffReason.NEEDS_APPROVAL,
        request=Request(intent=Intent.REFUND, order_number="342"),
    )

    text = describe(ticket)

    assert "\x1b" not in text
    assert not any(line.startswith("#2") for line in text.splitlines())
    assert text.endswith("you can: approve, reject")
