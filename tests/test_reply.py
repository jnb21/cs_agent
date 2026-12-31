import pytest

from helpers import fake_client
from reply import TEMPLATES, TICKET_STATUSES, template_reply, write_reply
from router import HandledRequest
from schemas import Intent, Request
from workflows.result import (
    HandoffReason,
    Outcome,
    TicketStatus,
    TicketSummary,
    WorkflowResult,
)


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


def test_reply_from_claude_is_used():
    client, _ = fake_client(("Good news, order 123 has shipped!", "end_turn"))

    reply = write_reply("Hi", [handled(Outcome.FOUND, "123", "shipped")], client)

    assert reply == "Good news, order 123 has shipped!"


def test_claude_gets_the_facts_but_no_internal_details():
    client, sent = fake_client(("ok", "end_turn"))
    crashed = HandledRequest(
        request=Request(intent=Intent.REFUND, order_number="342"),
        result=WorkflowResult(
            outcome=Outcome.NEEDS_HUMAN, handoff_reason=HandoffReason.WORKFLOW_FAILED
        ),
    )

    write_reply("Refund order 342", [crashed], client)

    content = sent[0]["messages"][0]["content"]
    assert "Refund order 342" in content
    assert template_reply([crashed]) in content
    assert "workflow_failed" not in content


@pytest.mark.parametrize(
    "bad_reply",
    [401, ("", "refusal"), ("Your order 1", "max_tokens"), (" ", "end_turn")],
    ids=["API error", "refusal", "cut short", "blank"],
)
def test_template_is_used_when_claude_fails(bad_reply):
    client, _ = fake_client(bad_reply)
    results = [handled(Outcome.FOUND, "123", "shipped")]

    assert write_reply("Hi", results, client) == template_reply(results)


def test_policy_is_given_word_for_word():
    item = HandledRequest(
        request=Request(intent=Intent.POLICY_QUESTION),
        result=WorkflowResult(outcome=Outcome.POLICY_FOUND, policy="30 days."),
    )

    assert template_reply([item]) == "30 days."


@pytest.mark.parametrize("status", list(TicketStatus))
def test_every_ticket_status_has_words(status):
    assert status in TICKET_STATUSES


def test_each_earlier_request_is_reported():
    item = HandledRequest(
        request=Request(intent=Intent.REQUEST_STATUS),
        result=WorkflowResult(
            outcome=Outcome.REQUEST_STATUS,
            tickets=[
                TicketSummary(
                    status=TicketStatus.REJECTED,
                    intent=Intent.REFUND,
                    order_number="342",
                ),
                TicketSummary(status=TicketStatus.OPEN),
            ],
        ),
    )

    assert template_reply([item]) == (
        "Your refund request about order 342 has been declined. "
        "Your request is still waiting for a colleague."
    )


def test_missing_earlier_request_names_the_order_only_if_given():
    without = template_reply([handled(Outcome.NO_EARLIER_REQUEST)])
    with_number = template_reply([handled(Outcome.NO_EARLIER_REQUEST, "342")])

    assert without == "I couldn't find an earlier request from you."
    assert with_number == "I couldn't find an earlier request from you about order 342."
