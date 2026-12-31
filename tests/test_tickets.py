import sqlite3

import pytest

from conversations import Exchange
from schemas import Intent, Request
from tickets import Ticket, TicketError, decide, load_tickets, save_ticket
from workflows.result import HandoffReason, TicketStatus

APPROVED, REJECTED, CLOSED = (
    TicketStatus.APPROVED,
    TicketStatus.REJECTED,
    TicketStatus.CLOSED,
)


@pytest.fixture
def path(tmp_path):
    return tmp_path / "tickets.db"


def refund(customer_id="cust_1", number="342", intent=Intent.REFUND):
    return Ticket(
        customer_id=customer_id,
        message="Hello,\nplease refund'); DROP TABLE tickets;--",
        reason=HandoffReason.NEEDS_APPROVAL,
        request=Request(intent=intent, order_number=number),
        history=[Exchange(customer_id=customer_id, message="Hi", reply="Hello!")],
    )


def not_classified():
    return Ticket(
        customer_id="cust_1", message="???", reason=HandoffReason.NOT_CLASSIFIED
    )


def test_tickets_come_back_as_they_were_saved(path):
    tickets = [refund(), not_classified()]

    assert all(save_ticket(ticket, path) for ticket in tickets)

    loaded = load_tickets(path)
    assert [t.id for t in loaded] == [1, 2]
    assert [t.model_copy(update={"id": None}) for t in loaded] == tickets


def test_ticket_that_cannot_be_saved_raises(tmp_path):
    with pytest.raises(sqlite3.Error):
        save_ticket(refund(), tmp_path / "missing_folder" / "tickets.db")


def test_customer_only_gets_their_own_tickets(path):
    save_ticket(refund("cust_1"), path)
    save_ticket(refund("cust_2"), path)

    assert [t.customer_id for t in load_tickets(path, "cust_2")] == ["cust_2"]


def test_same_open_request_is_saved_once(path):
    assert save_ticket(refund(), path)
    assert not save_ticket(refund(), path)

    # Each of these differs in one way, so none is a duplicate.
    assert save_ticket(refund(customer_id="cust_2"), path)
    assert save_ticket(refund(number="123"), path)
    assert save_ticket(refund(intent=Intent.RETURN), path)


def test_request_can_be_made_again_after_a_decision(path):
    save_ticket(refund(), path)
    decide(1, REJECTED, path)

    assert save_ticket(refund(), path)


def test_tickets_without_an_order_are_never_duplicates(path):
    assert save_ticket(not_classified(), path)
    assert save_ticket(not_classified(), path)
    assert save_ticket(refund(number=None), path)
    assert save_ticket(refund(number=None), path)


@pytest.mark.parametrize(
    ("ticket", "status"),
    [(refund(), APPROVED), (refund(), REJECTED), (not_classified(), CLOSED)],
)
def test_allowed_decision_is_saved(path, ticket, status):
    save_ticket(ticket, path)

    assert decide(1, status, path).status is status
    assert load_tickets(path)[0].status is status


@pytest.mark.parametrize(
    ("ticket", "status"),
    [(refund(), CLOSED), (refund(), TicketStatus.OPEN), (not_classified(), APPROVED)],
)
def test_decision_that_does_not_fit_the_ticket_is_refused(path, ticket, status):
    save_ticket(ticket, path)

    with pytest.raises(TicketError):
        decide(1, status, path)
    assert load_tickets(path)[0].status is TicketStatus.OPEN


def test_decision_is_final(path):
    save_ticket(refund(), path)
    decide(1, REJECTED, path)

    with pytest.raises(TicketError):
        decide(1, APPROVED, path)
    assert load_tickets(path)[0].status is REJECTED


def test_unknown_ticket_cannot_be_decided(path):
    with pytest.raises(TicketError):
        decide(1, APPROVED, path)
