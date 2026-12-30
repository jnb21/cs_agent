"""Answer questions about the store's rules."""

from schemas import PolicyTopic, Request
from workflows.human_handoff import human_handoff
from workflows.result import Outcome, WorkflowResult

# Made-up store rules, typical of Canadian online stores. Customers are told
# these as fact, so a real store must check them, including provincial law.
POLICIES = {
    PolicyTopic.RETURNS: (
        "Items can be returned within 30 days of delivery if they are unused and "
        "in their original packaging."
    ),
    PolicyTopic.REFUNDS: (
        "Approved refunds go back to the original payment method within 10 "
        "business days of us receiving the returned item."
    ),
    PolicyTopic.DELIVERY: (
        "Standard delivery within Canada usually takes 3 to 7 business days."
    ),
    PolicyTopic.CANCELLATION: (
        "Orders can be cancelled within 24 hours of being placed, as long as they "
        "have not shipped."
    ),
}


def policy_question(request: Request, customer_id: str) -> WorkflowResult:
    """Give the written rule. If there is none, a person answers."""
    if request.policy_topic is None:
        return human_handoff(request, customer_id)
    return WorkflowResult(
        outcome=Outcome.POLICY_FOUND, policy=POLICIES[request.policy_topic]
    )
