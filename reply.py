"""Turn results into a message for the customer."""

from router import HandledRequest
from workflows.result import Outcome

# Only say what our code has really done. Never promise a refund or a date.
TEMPLATES = {
    Outcome.FOUND: "The status of your order {number} is: {status}.",
    Outcome.NOT_FOUND: "I couldn't find order {number}. Could you check the number?",
    Outcome.NEEDS_ORDER_NUMBER: "Could you send me your order number?",
    Outcome.NEEDS_HUMAN: (
        "I've passed your request about order {number} to a colleague."
    ),
}
NEEDS_HUMAN_NO_NUMBER = "I've passed your message to a colleague."


def template_reply(handled: list[HandledRequest]) -> str:
    """Return one message that covers every request, without using Claude."""
    sentences = [sentence_for(item) for item in handled]
    # dict.fromkeys removes repeats and keeps the order.
    return " ".join(dict.fromkeys(sentences))


def sentence_for(item: HandledRequest) -> str:
    number = item.request.order_number if item.request else None
    if item.result.outcome is Outcome.NEEDS_HUMAN and number is None:
        return NEEDS_HUMAN_NO_NUMBER
    template = TEMPLATES[item.result.outcome]
    return template.format(number=number, status=item.result.order_status)
