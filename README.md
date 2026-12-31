# Customer Service Agent

A simulated support agent for an online store. Claude understands the customer
and words the reply. Plain Python decides what happens, and a person approves
anything that costs money.

## Run it

```sh
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Put `ANTHROPIC_API_KEY=...` in `.env` (git ignores it), then:

```sh
set -a; source .env; set +a    # load the key into this terminal
python chat.py cust_1          # talk to the agent as a customer
python review.py list          # see open tickets as a colleague
python review.py approve 1     # or: reject 1, close 1
python -m pytest               # no key needed
```

Each chat message normally makes two paid calls to Claude.

Try: "I want a refund, it arrived broken", then "342". Approve the ticket in a
second terminal, then ask "any news on my refund?".

## How a message is handled

1. `conversations.py` loads the customer's last 5 exchanges.
2. `classifier.py` asks Claude what the newest message requests.
3. `router.py` sends each request to its workflow in `workflows/`.
4. `tickets.py` saves a ticket for each request that needs a person.
5. `reply.py` asks Claude to word the facts, or uses templates if that fails.
6. `agent.py` runs these steps and remembers the exchange.

A ticket that needs approval goes from open to approved or rejected. Any other
ticket goes from open to closed. Decisions are final.

## Limits

- Orders and policies are made up, and live in the code.
- `chat.py` takes the customer's id as an argument. A real app must take it from
  a login. Anyone who can run `review.py` can approve.
- Approving a ticket records the decision. It does not pay a refund or change
  the order.
- Customers hear about a decision only when they ask.
- Conversations are read from one file each time, which is slow if it grows large.
