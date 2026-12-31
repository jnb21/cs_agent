"""Tests for the code around Claude. They use fake replies and cost nothing.

They do not show whether Claude classifies well; that needs real calls.
"""

import anthropic
import pytest

from classifier import INSTRUCTIONS, ClassificationError, classify
from conversations import Exchange
from helpers import fake_client
from schemas import Intent, PolicyTopic

GOOD = '{"requests": [{"intent": "refund", "order_number": "1042", "reason": null}]}'
BAD = '{"requests": [{"intent": "banana"}]}'


@pytest.mark.parametrize("intent", list(Intent))
def test_every_intent_is_explained_to_claude(intent):
    assert f"- {intent.value}: " in INSTRUCTIONS


@pytest.mark.parametrize("topic", list(PolicyTopic))
def test_every_policy_topic_is_explained_to_claude(topic):
    assert f"- {topic.value}: " in INSTRUCTIONS


def test_good_reply_becomes_a_result():
    client, sent = fake_client((GOOD, "end_turn"))

    result = classify("Refund order 1042", client)

    assert result.requests[0].intent is Intent.REFUND
    assert result.requests[0].order_number == "1042"
    assert sent[0]["messages"] == [{"role": "user", "content": "Refund order 1042"}]


def test_history_is_sent_in_order_and_apart_from_the_newest_message():
    client, sent = fake_client((GOOD, "end_turn"))
    history = [
        Exchange(customer_id="cust_1", message="Hi", reply="How can I help?"),
        Exchange(customer_id="cust_1", message="A refund", reply="Which order?"),
    ]

    classify("1042", client, history)

    assert sent[0]["messages"][0]["content"] == """\
<earlier_conversation>
<customer>
Hi
</customer>
<our_reply>
How can I help?
</our_reply>
<customer>
A refund
</customer>
<our_reply>
Which order?
</our_reply>
</earlier_conversation>
<newest_message>
1042
</newest_message>"""


def test_blank_message_is_unclear_without_calling_claude():
    client, sent = fake_client()

    assert classify("  \n", client).requests[0].intent is Intent.UNCLEAR
    assert sent == []


@pytest.mark.parametrize(
    "first_reply",
    [(BAD, "end_turn"), ("", "schema_enforcement_failed"), (GOOD[:20], "max_tokens")],
    ids=["invalid value", "schema never matched", "cut short"],
)
def test_unusable_reply_is_retried(first_reply):
    client, sent = fake_client(first_reply, (GOOD, "end_turn"))

    assert classify("Refund order 1042", client).requests[0].intent is Intent.REFUND
    assert len(sent) == 2


def test_gives_up_after_two_bad_replies():
    client, sent = fake_client((BAD, "end_turn"), (BAD, "end_turn"))

    with pytest.raises(ClassificationError):
        classify("Refund order 1042", client)
    assert len(sent) == 2


def test_refusal_is_not_retried():
    client, sent = fake_client(("", "refusal"))

    with pytest.raises(ClassificationError):
        classify("Refund order 1042", client)
    assert len(sent) == 1


def test_bad_api_key_is_not_hidden():
    client, _ = fake_client(401)

    with pytest.raises(anthropic.AuthenticationError):
        classify("Refund order 1042", client)


def test_customer_data_in_bad_output_is_not_logged(caplog):
    leaky = '{"requests": [{"intent": "sara@example.com"}]}'
    client, _ = fake_client((leaky, "end_turn"), (GOOD, "end_turn"))

    classify("Refund order 1042", client)

    assert "invalid output" in caplog.text
    assert "sara@example.com" not in caplog.text
