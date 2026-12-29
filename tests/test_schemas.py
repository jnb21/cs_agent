import pytest
from pydantic import ValidationError

from schemas import Intent, MessageResult, Reason


def test_message_with_two_requests():
    result = MessageResult.model_validate_json(
        '{"requests": [{"intent": "cancel", "order_number": "1043"},'
        ' {"intent": "policy_question"}]}'
    )

    cancel, policy = result.requests
    assert cancel.intent is Intent.CANCEL
    assert cancel.order_number == "1043"
    assert policy.intent is Intent.POLICY_QUESTION
    assert policy.order_number is None


def test_reason_is_parsed():
    result = MessageResult.model_validate(
        {"requests": [{"intent": "refund", "reason": "broken_item"}]}
    )
    assert result.requests[0].reason is Reason.BROKEN_ITEM


def test_order_not_received_is_a_valid_intent():
    result = MessageResult.model_validate(
        {"requests": [{"intent": "order_not_received", "order_number": "1042"}]}
    )
    assert result.requests[0].intent is Intent.ORDER_NOT_RECEIVED


@pytest.mark.parametrize(
    "bad_output",
    [
        {"requests": [{"intent": "banana"}]},
        {"requests": [{"order_number": "1042"}]},
        {"requests": [{"intent": "refund", "reason": "bored"}]},
        {"requests": [{"intent": "refund", "order_number": 1042}]},
        {"requests": [{"intent": "refund", "order_number": ""}]},
        {"requests": [{"intent": "refund", "refund_approved": True}]},
        {"requests": []},
    ],
    ids=[
        "unknown intent",
        "missing intent",
        "unknown reason",
        "numeric order number",
        "blank order number",
        "unexpected field",
        "no requests",
    ],
)
def test_bad_model_output_is_rejected(bad_output):
    with pytest.raises(ValidationError):
        MessageResult.model_validate(bad_output)
