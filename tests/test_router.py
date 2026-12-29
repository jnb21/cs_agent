import router
from router import route
from schemas import Intent, MessageResult, Request
from workflows import Outcome


def test_each_request_gets_a_result_in_order():
    message = MessageResult(
        requests=[
            Request(intent=Intent.ORDER_STATUS, order_number="123"),
            Request(intent=Intent.ORDER_STATUS),
        ]
    )

    results = route(message, "cust_1")

    assert [r.outcome for r in results] == [
        Outcome.FOUND,
        Outcome.NEEDS_ORDER_NUMBER,
    ]


def test_intent_without_a_workflow_goes_to_a_human():
    message = MessageResult(requests=[Request(intent=Intent.OTHER)])

    results = route(message, "cust_1")

    assert [r.outcome for r in results] == [Outcome.NEEDS_HUMAN]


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

    results = route(message, "cust_1")

    assert [r.outcome for r in results] == [Outcome.NEEDS_HUMAN, Outcome.FOUND]
    assert "database down" in caplog.text  # the team can see what broke
