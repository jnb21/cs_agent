import pytest

from reply import TEMPLATES, template_reply
from router import HandledRequest
from schemas import Intent, Request
from workflows.result import Outcome, WorkflowResult


def handled(outcome, number=None, status=None):
    return HandledRequest(
        request=Request(intent=Intent.OTHER, order_number=number),
        result=WorkflowResult(outcome=outcome, order_status=status),
    )


@pytest.mark.parametrize("outcome", list(Outcome))
def test_every_outcome_has_a_sentence(outcome):
    assert outcome in TEMPLATES


def test_reply_covers_every_request_in_order():
    reply = template_reply(
        [
            handled(Outcome.FOUND, "123", "shipped"),
            handled(Outcome.NEEDS_HUMAN, "342"),
            handled(Outcome.NOT_FOUND, "999"),
        ]
    )

    assert reply == (
        "The status of your order 123 is: shipped. "
        "I've passed your request about order 342 to a colleague. "
        "I couldn't find order 999. Could you check the number?"
    )


def test_same_sentence_is_not_repeated():
    missing_number = handled(Outcome.NEEDS_ORDER_NUMBER)

    reply = template_reply([missing_number, missing_number])

    assert reply == "Could you send me your order number?"


def test_missing_order_number_never_shows_as_none():
    not_classified = HandledRequest(
        request=None, result=WorkflowResult(outcome=Outcome.NEEDS_HUMAN)
    )

    for item in (not_classified, handled(Outcome.NEEDS_HUMAN)):
        assert template_reply([item]) == "I've passed your message to a colleague."
