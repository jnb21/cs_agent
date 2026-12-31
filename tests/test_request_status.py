from schemas import Intent, Request
from tickets import Ticket, save_ticket
from workflows.request_status import request_status
from workflows.result import HandoffReason, Outcome


def save_refund(path, customer_id, number):
    ticket = Ticket(
        customer_id=customer_id,
        message="Refund please",
        reason=HandoffReason.NEEDS_APPROVAL,
        request=Request(intent=Intent.REFUND, order_number=number),
    )
    save_ticket(ticket, path)


def ask(path, customer_id, number=None):
    request = Request(intent=Intent.REQUEST_STATUS, order_number=number)
    return request_status(request, customer_id, path)


def test_only_the_named_order_is_reported(tmp_path):
    path = tmp_path / "tickets.db"
    save_refund(path, "cust_1", "123")
    save_refund(path, "cust_1", "342")

    result = ask(path, "cust_1", "342")

    assert result.outcome is Outcome.REQUEST_STATUS
    assert [t.order_number for t in result.tickets] == ["342"]


def test_latest_requests_are_reported_when_no_order_is_named(tmp_path):
    path = tmp_path / "tickets.db"
    for number in ("1", "2", "3", "4"):
        save_refund(path, "cust_1", number)

    assert [t.order_number for t in ask(path, "cust_1").tickets] == ["2", "3", "4"]


def test_another_customers_request_is_never_reported(tmp_path):
    path = tmp_path / "tickets.db"
    save_refund(path, "cust_2", "500")

    assert ask(path, "cust_1").outcome is Outcome.NO_EARLIER_REQUEST
    assert ask(path, "cust_1", "500").outcome is Outcome.NO_EARLIER_REQUEST
