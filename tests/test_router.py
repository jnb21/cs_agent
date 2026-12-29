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
