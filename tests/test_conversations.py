from conversations import Exchange, load_recent, save_exchange


def exchange(customer_id, message):
    return Exchange(customer_id=customer_id, message=message, reply="ok")


def test_first_customer_has_no_history(tmp_path):
    assert load_recent("cust_1", tmp_path / "conversations.jsonl") == []


def test_only_the_latest_exchanges_are_loaded_oldest_first(tmp_path):
    path = tmp_path / "conversations.jsonl"
    saved = [exchange("cust_1", f"line one\nmessage {n}") for n in range(7)]
    for item in saved:
        save_exchange(item, path)

    assert load_recent("cust_1", path) == saved[-5:]


def test_customers_never_see_each_others_messages(tmp_path):
    path = tmp_path / "conversations.jsonl"
    mine = exchange("cust_1", "Where is my order?")
    save_exchange(mine, path)
    # Enough to push cust_1 out of the last 5 lines of the file.
    for n in range(6):
        save_exchange(exchange("cust_2", f"private {n}"), path)

    assert load_recent("cust_1", path) == [mine]
