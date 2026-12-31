"""Talk to the agent in the terminal.

Try it: python chat.py cust_1
"""

import argparse
import logging

import anthropic

from agent import handle_message


def main() -> None:
    parser = argparse.ArgumentParser(description="Talk to the customer service agent.")
    # Stands in for the login: a real app would take this from the session.
    parser.add_argument("customer_id", nargs="?", default="cust_1")
    customer_id = parser.parse_args().customer_id

    logging.basicConfig(level=logging.WARNING, format="%(name)s: %(message)s")
    client = anthropic.Anthropic()
    print(f"You are {customer_id}. Press Ctrl+D to leave.")
    while True:
        try:
            message = input("\nYou: ")
        except (EOFError, KeyboardInterrupt):
            print()
            return
        print(f"Agent: {handle_message(message, customer_id, client).reply}")


if __name__ == "__main__":
    main()
