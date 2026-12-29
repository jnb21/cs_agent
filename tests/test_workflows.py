from schemas import Intent, Request
from workflows.order_status import order_status
from workflows.result import Outcome


def test_found_order_returns_its_status():
    request = Request(intent=Intent.ORDER_STATUS, order_number="123")

    result = order_status(request, "cust_1")

    assert result.outcome is Outcome.FOUND
    assert result.order_status == "shipped"


def test_missing_order_number_is_asked_for():
    request = Request(intent=Intent.ORDER_STATUS)

    result = order_status(request, "cust_1")

    assert result.outcome is Outcome.NEEDS_ORDER_NUMBER


def test_unknown_order_is_not_found():
    request = Request(intent=Intent.ORDER_STATUS, order_number="999")

    result = order_status(request, "cust_1")

    assert result.outcome is Outcome.NOT_FOUND


def test_another_customers_order_looks_like_an_unknown_one():
    unknown = Request(intent=Intent.ORDER_STATUS, order_number="999")
    not_theirs = Request(intent=Intent.ORDER_STATUS, order_number="500")

    result = order_status(not_theirs, "cust_1")

    assert result.outcome is Outcome.NOT_FOUND
    assert result.order_status is None
    assert result == order_status(unknown, "cust_1")
    # The order is real: its owner can see it.
    assert order_status(not_theirs, "cust_2").outcome is Outcome.FOUND
