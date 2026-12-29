import pytest

from agent import handle_message
from helpers import fake_client
from workflows.result import Outcome

TWO_REQUESTS = """{"requests": [
    {"intent": "order_status", "order_number": "123"},
    {"intent": "other"}
]}"""


def test_message_goes_all_the_way_to_results():
    client, _ = fake_client((TWO_REQUESTS, "end_turn"))

    handled = handle_message("Where is order 123? Also...", "cust_1", client)

    assert [h.result.outcome for h in handled] == [Outcome.FOUND, Outcome.NEEDS_HUMAN]
    assert handled[0].request.order_number == "123"
    assert handled[0].result.order_status == "shipped"


@pytest.mark.parametrize(
    "reply", [("", "refusal"), 401], ids=["Claude refuses", "API error"]
)
def test_customer_goes_to_a_human_when_claude_fails(reply, caplog):
    client, _ = fake_client(reply)

    handled = handle_message("Where is order 123?", "cust_1", client)

    assert [h.result.outcome for h in handled] == [Outcome.NEEDS_HUMAN]
    assert handled[0].request is None
    assert "could not classify" in caplog.text
