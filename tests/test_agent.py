import pytest

from agent import handle_message
from helpers import fake_client
from reply import NEEDS_HUMAN_NO_NUMBER
from tickets import Ticket
from workflows.result import HandoffReason, Outcome

TWO_REQUESTS = """{"requests": [
    {"intent": "order_status", "order_number": "123"},
    {"intent": "other"}
]}"""


def read_tickets(path):
    lines = path.read_text(encoding="utf-8").splitlines()
    return [Ticket.model_validate_json(line) for line in lines]


def test_message_goes_all_the_way_to_results(tmp_path):
    client, _ = fake_client((TWO_REQUESTS, "end_turn"), ("It shipped!", "end_turn"))
    tickets_file = tmp_path / "tickets.jsonl"
    message = "Where is order 123? Also..."

    response = handle_message(message, "cust_1", client, tickets_file)

    assert response.reply == "It shipped!"
    handled = response.handled
    assert [h.result.outcome for h in handled] == [Outcome.FOUND, Outcome.NEEDS_HUMAN]
    assert handled[0].request.order_number == "123"
    assert handled[0].result.order_status == "shipped"

    # Only the second request needs a person.
    [ticket] = read_tickets(tickets_file)
    assert ticket.customer_id == "cust_1"
    assert ticket.message == message
    assert ticket.reason is HandoffReason.NO_WORKFLOW
    assert ticket.request == handled[1].request


@pytest.mark.parametrize(
    "reply", [("", "refusal"), 401], ids=["Claude refuses", "API error"]
)
def test_customer_goes_to_a_human_when_claude_fails(reply, caplog, tmp_path):
    client, _ = fake_client(reply, reply)  # classifying and replying both fail
    tickets_file = tmp_path / "tickets.jsonl"

    response = handle_message("Where is order 123?", "cust_1", client, tickets_file)

    assert response.reply == NEEDS_HUMAN_NO_NUMBER
    handled = response.handled
    assert [h.result.outcome for h in handled] == [Outcome.NEEDS_HUMAN]
    assert handled[0].result.handoff_reason is HandoffReason.NOT_CLASSIFIED
    assert handled[0].request is None
    assert "could not classify" in caplog.text

    [ticket] = read_tickets(tickets_file)
    assert ticket.message == "Where is order 123?"
    assert ticket.reason is HandoffReason.NOT_CLASSIFIED
    assert ticket.request is None


def test_no_reply_is_written_if_the_ticket_cannot_be_saved(tmp_path):
    client, sent = fake_client((TWO_REQUESTS, "end_turn"), ("Passed on!", "end_turn"))

    with pytest.raises(OSError):
        handle_message("Hi", "cust_1", client, tmp_path / "missing" / "tickets.jsonl")
    assert len(sent) == 1  # only the classifier called Claude
