from datetime import datetime, timedelta, timezone

import pytest

from schemas import Intent, PolicyTopic, Request
from workflows.cancel import cancel
from workflows.order_review import order_review
from workflows.order_status import order_status
from workflows.orders import ORDERS, Order
from workflows.policy_question import POLICIES, policy_question
from workflows.result import HandoffReason, Outcome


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


@pytest.mark.parametrize("workflow", [order_review, cancel])
@pytest.mark.parametrize(
    ("number", "outcome"),
    [
        (None, Outcome.NEEDS_ORDER_NUMBER),
        ("999", Outcome.NOT_FOUND),
        ("123", Outcome.NOT_FOUND),  # belongs to cust_1
        ("500", Outcome.NEEDS_HUMAN),
    ],
    ids=["no number", "unknown", "someone else's", "their own"],
)
def test_a_person_only_gets_requests_about_the_customers_own_order(
    workflow, number, outcome
):
    request = Request(intent=Intent.CANCEL, order_number=number)

    result = workflow(request, "cust_2")

    assert result.outcome is outcome
    if outcome is Outcome.NEEDS_HUMAN:
        assert result.handoff_reason is HandoffReason.NEEDS_APPROVAL


@pytest.mark.parametrize(
    ("number", "status"), [("123", "shipped"), ("342", "delivered")]
)
def test_order_that_has_left_cannot_be_cancelled(number, status):
    request = Request(intent=Intent.CANCEL, order_number=number)

    result = cancel(request, "cust_1")

    assert result.outcome is Outcome.TOO_LATE_TO_CANCEL
    assert result.order_status == status


@pytest.mark.parametrize(
    ("status", "age", "outcome"),
    [
        ("processing", timedelta(hours=23, minutes=59), Outcome.NEEDS_HUMAN),
        ("processing", timedelta(hours=24, minutes=1), Outcome.TOO_LATE_TO_CANCEL),
        ("shipped", timedelta(hours=1), Outcome.TOO_LATE_TO_CANCEL),
    ],
    ids=["within 24 hours", "after 24 hours", "shipped early"],
)
def test_cancelling_depends_on_age_and_status(monkeypatch, status, age, outcome):
    ordered_at = datetime.now(timezone.utc) - age
    order = Order(customer_id="cust_1", status=status, ordered_at=ordered_at)
    monkeypatch.setitem(ORDERS, "700", order)

    result = cancel(Request(intent=Intent.CANCEL, order_number="700"), "cust_1")

    assert result.outcome is outcome


@pytest.mark.parametrize("topic", list(PolicyTopic))
def test_every_policy_topic_has_an_answer(topic):
    request = Request(intent=Intent.POLICY_QUESTION, policy_topic=topic)

    result = policy_question(request, "cust_1")

    assert result.outcome is Outcome.POLICY_FOUND
    assert result.policy == POLICIES[topic]


def test_question_without_a_written_policy_goes_to_a_human():
    result = policy_question(Request(intent=Intent.POLICY_QUESTION), "cust_1")

    assert result.outcome is Outcome.NEEDS_HUMAN
