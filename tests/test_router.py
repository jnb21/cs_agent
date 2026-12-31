import pytest

import router
from router import route
from schemas import Intent, MessageResult, Request
from workflows.result import HandoffReason, Outcome


def test_each_request_gets_a_result_in_order():
    message = MessageResult(
        requests=[
            Request(intent=Intent.ORDER_STATUS, order_number="123"),
            Request(intent=Intent.ORDER_STATUS),
        ]
    )

    handled = route(message, "cust_1")

    assert [h.result.outcome for h in handled] == [
        Outcome.FOUND,
        Outcome.NEEDS_ORDER_NUMBER,
    ]
    assert [h.request for h in handled] == message.requests


def test_intent_without_a_workflow_goes_to_a_human():
    message = MessageResult(requests=[Request(intent=Intent.OTHER)])

    handled = route(message, "cust_1")

    assert [h.result.outcome for h in handled] == [Outcome.NEEDS_HUMAN]
    assert handled[0].result.handoff_reason is HandoffReason.NO_WORKFLOW


@pytest.mark.parametrize(
    ("intent", "outcome", "reason"),
    [
        (Intent.REFUND, Outcome.NEEDS_HUMAN, HandoffReason.NEEDS_APPROVAL),
        (Intent.RETURN, Outcome.NEEDS_HUMAN, HandoffReason.NEEDS_APPROVAL),
        (Intent.REPLACEMENT, Outcome.NEEDS_HUMAN, HandoffReason.NEEDS_APPROVAL),
        (Intent.ORDER_NOT_RECEIVED, Outcome.NEEDS_HUMAN, HandoffReason.NEEDS_APPROVAL),
        (Intent.ITEM_PROBLEM, Outcome.NEEDS_HUMAN, HandoffReason.NEEDS_APPROVAL),
        (Intent.CANCEL, Outcome.TOO_LATE_TO_CANCEL, None),
        (Intent.HUMAN_AGENT, Outcome.NEEDS_HUMAN, HandoffReason.CUSTOMER_ASKED),
        (Intent.POLICY_QUESTION, Outcome.NEEDS_HUMAN, HandoffReason.NO_WORKFLOW),
        (Intent.REQUEST_STATUS, Outcome.NO_EARLIER_REQUEST, None),
        (Intent.NO_REQUEST, Outcome.NO_REQUEST, None),
        (Intent.UNCLEAR, Outcome.NEEDS_DETAILS, None),
    ],
)
def test_each_intent_reaches_its_workflow(intent, outcome, reason, tmp_path):
    message = MessageResult(requests=[Request(intent=intent, order_number="342")])

    [handled] = route(message, "cust_1", tmp_path / "tickets.db")

    assert handled.result.outcome is outcome
    assert handled.result.handoff_reason is reason


def test_crash_does_not_stop_the_next_request(monkeypatch, caplog):
    def broken(request, customer_id):
        raise RuntimeError("database down")

    monkeypatch.setitem(router.WORKFLOWS, Intent.REFUND, broken)
    message = MessageResult(
        requests=[
            Request(intent=Intent.REFUND, order_number="342"),
            Request(intent=Intent.ORDER_STATUS, order_number="123"),
        ]
    )

    handled = route(message, "cust_1")

    assert [h.result.outcome for h in handled] == [Outcome.NEEDS_HUMAN, Outcome.FOUND]
    assert handled[0].result.handoff_reason is HandoffReason.WORKFLOW_FAILED
    assert handled[1].result.handoff_reason is None
    assert [h.request for h in handled] == message.requests
    assert "database down" in caplog.text  # the team can see what broke
