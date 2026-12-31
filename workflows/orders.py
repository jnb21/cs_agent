"""Find a customer's order."""

from datetime import datetime, timedelta, timezone

from pydantic import BaseModel


class Order(BaseModel):
    customer_id: str
    status: str
    ordered_at: datetime


def ago(**time: int) -> datetime:
    return datetime.now(timezone.utc) - timedelta(**time)


# Fake data standing in for the store's database. Dates are relative to when the
# program starts, so there is always an order that can still be cancelled.
ORDERS = {
    "123": Order(customer_id="cust_1", status="shipped", ordered_at=ago(days=3)),
    "342": Order(customer_id="cust_1", status="delivered", ordered_at=ago(days=10)),
    "610": Order(customer_id="cust_1", status="processing", ordered_at=ago(hours=2)),
    "611": Order(customer_id="cust_1", status="processing", ordered_at=ago(days=2)),
    "500": Order(customer_id="cust_2", status="processing", ordered_at=ago(hours=2)),
}


def find_order(order_number: str, customer_id: str) -> Order | None:
    """Return the order, or None if it does not exist or is someone else's.

    Same answer for both, so nobody can find out which order numbers are real.
    """
    order = ORDERS.get(order_number)
    if order is None or order.customer_id != customer_id:
        return None
    return order
