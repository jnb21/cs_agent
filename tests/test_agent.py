import sqlite3

import pytest

from agent import handle_message
from helpers import fake_client
from reply import NEEDS_HUMAN_NO_NUMBER
from tickets import decide, load_tickets
from workflows.result import HandoffReason, Outcome, TicketStatus

TWO_REQUESTS = """{"requests": [
    {"intent": "order_status", "order_number": "123"},
    {"intent": "other"}
]}"""
REFUND_NO_NUMBER = '{"requests": [{"intent": "refund"}]}'
REFUND_342 = '{"requests": [{"intent": "refund", "order_number": "342"}]}'


def test_message_goes_all_the_way_to_results(tmp_path):
    client, _ = fake_client((TWO_REQUESTS, "end_turn"), ("It shipped!", "end_turn"))
    tickets_file = tmp_path / "tickets.db"
    message = "Where is order 123? Also..."

    response = handle_message(
        message, "cust_1", client, tickets_file, tmp_path / "conversations.jsonl"
    )

    assert response.reply == "It shipped!"
    handled = response.handled
    assert [h.result.outcome for h in handled] == [Outcome.FOUND, Outcome.NEEDS_HUMAN]
    assert handled[0].request.order_number == "123"
    assert handled[0].result.order_status == "shipped"

    # Only the second request needs a person.
    [ticket] = load_tickets(tickets_file)
    assert ticket.customer_id == "cust_1"
    assert ticket.message == message
    assert ticket.reason is HandoffReason.NO_WORKFLOW
    assert ticket.request == handled[1].request


@pytest.mark.parametrize(
    "reply", [("", "refusal"), 401], ids=["Claude refuses", "API error"]
)
def test_customer_goes_to_a_human_when_claude_fails(reply, caplog, tmp_path):
    client, _ = fake_client(reply, reply)  # classifying and replying both fail
    tickets_file = tmp_path / "tickets.db"

    response = handle_message(
        "Where is order 123?",
        "cust_1",
        client,
        tickets_file,
        tmp_path / "conversations.jsonl",
    )

    assert response.reply == NEEDS_HUMAN_NO_NUMBER
    handled = response.handled
    assert [h.result.outcome for h in handled] == [Outcome.NEEDS_HUMAN]
    assert handled[0].result.handoff_reason is HandoffReason.NOT_CLASSIFIED
    assert handled[0].request is None
    assert "could not classify" in caplog.text

    [ticket] = load_tickets(tickets_file)
    assert ticket.message == "Where is order 123?"
    assert ticket.reason is HandoffReason.NOT_CLASSIFIED
    assert ticket.request is None


def test_customer_can_answer_our_question_in_the_next_message(tmp_path):
    client, sent = fake_client(
        (REFUND_NO_NUMBER, "end_turn"),
        ("Which order?", "end_turn"),
        (REFUND_342, "end_turn"),
        ("Passed on!", "end_turn"),
    )
    tickets_file = tmp_path / "tickets.db"
    conversations_file = tmp_path / "conversations.jsonl"

    first = handle_message(
        "I want a refund", "cust_1", client, tickets_file, conversations_file
    )
    assert first.handled[0].result.outcome is Outcome.NEEDS_ORDER_NUMBER
    assert load_tickets(tickets_file) == []  # nothing for a person to do yet

    handle_message("342", "cust_1", client, tickets_file, conversations_file)

    # Calls 0 and 1 were the first message, so 2 classifies the second one.
    classified = sent[2]["messages"][0]["content"]
    assert "I want a refund" in classified
    assert "Which order?" in classified

    [ticket] = load_tickets(tickets_file)
    assert ticket.reason is HandoffReason.NEEDS_APPROVAL
    assert ticket.request.order_number == "342"
    # "342" alone would tell a colleague nothing.
    assert [e.message for e in ticket.history] == ["I want a refund"]


def test_repeated_request_does_not_open_a_second_ticket(tmp_path):
    client, _ = fake_client(*[(REFUND_342, "end_turn"), ("ok", "end_turn")] * 2)
    files = tmp_path / "tickets.db", tmp_path / "conversations.jsonl"

    handle_message("Refund 342", "cust_1", client, *files)
    second = handle_message("Refund 342!", "cust_1", client, *files)

    assert second.handled[0].result.outcome is Outcome.ALREADY_OPEN
    assert len(load_tickets(files[0])) == 1


def test_customer_hears_what_a_person_decided(tmp_path):
    client, sent = fake_client(
        (REFUND_342, "end_turn"),
        ("Passed on!", "end_turn"),
        ('{"requests": [{"intent": "request_status"}]}', "end_turn"),
        ("Approved!", "end_turn"),
    )
    files = tmp_path / "tickets.db", tmp_path / "conversations.jsonl"

    handle_message("Refund 342", "cust_1", client, *files)
    [ticket] = load_tickets(files[0])
    decide(ticket.id, TicketStatus.APPROVED, files[0])
    handle_message("Any news on my refund?", "cust_1", client, *files)

    facts = sent[3]["messages"][0]["content"]
    assert "Your refund request about order 342 has been approved." in facts


def test_customer_still_gets_a_reply_if_the_history_is_corrupt(tmp_path, caplog):
    client, _ = fake_client(
        (REFUND_NO_NUMBER, "end_turn"), ("Which order?", "end_turn")
    )
    conversations_file = tmp_path / "conversations.jsonl"
    conversations_file.write_text("private words, not JSON\n", encoding="utf-8")

    response = handle_message(
        "Refund", "cust_1", client, tmp_path / "tickets.db", conversations_file
    )

    assert response.reply == "Which order?"
    assert "could not load the conversation" in caplog.text
    assert "private words" not in caplog.text


def test_customer_still_gets_a_reply_if_the_exchange_cannot_be_saved(
    tmp_path, caplog
):
    client, _ = fake_client(
        (REFUND_NO_NUMBER, "end_turn"), ("Which order?", "end_turn")
    )

    response = handle_message(
        "Refund",
        "cust_1",
        client,
        tmp_path / "tickets.db",
        tmp_path / "missing" / "conversations.jsonl",
    )

    assert response.reply == "Which order?"
    assert "could not save the conversation" in caplog.text


def test_no_reply_is_written_if_the_ticket_cannot_be_saved(tmp_path):
    client, sent = fake_client((TWO_REQUESTS, "end_turn"), ("Passed on!", "end_turn"))

    with pytest.raises(sqlite3.Error):
        handle_message(
            "Hi",
            "cust_1",
            client,
            tmp_path / "missing" / "tickets.db",
            tmp_path / "conversations.jsonl",
        )
    assert len(sent) == 1  # only the classifier called Claude
