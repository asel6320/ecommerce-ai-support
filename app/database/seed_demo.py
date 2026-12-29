"""Add a disposable, synthetic Telegram demo account to the original 40-order seed."""
from datetime import datetime, timedelta, timezone

from app.database.connection import SessionLocal
from app.database.models import Customer, Order

DEMO_CUSTOMER = "CDEMO"
DEMO_ORDERS = [
    ("20001", "Wireless Headphones", "In Transit", "Paid", -3, "None"),
    ("20002", "Smart Watch", "Delivered", "Paid", -2, "None"),
    ("20003", "Bluetooth Speaker", "Processing", "Paid", 3, "None"),
    ("20004", "Laptop Stand", "Cancelled", "Refunded", -1, "Completed"),
    ("20005", "Mechanical Keyboard", "Shipped", "Paid", 2, "None"),
    ("20006", "Wireless Mouse", "Pending", "Failed", 3, "None"),
    ("20007", "USB Hub", "In Transit", "Paid", 2, "None"),
]


def seed_demo():
    with SessionLocal.begin() as db:
        if not db.get(Customer, DEMO_CUSTOMER):
            db.add(Customer(customer_id=DEMO_CUSTOMER,
                            name="Capstone Demo Customer",
                            email="capstone-demo@example.com"))
            db.flush()
        now = datetime.now(timezone.utc)
        for order_id, product, status, payment, days, refund in DEMO_ORDERS:
            if db.get(Order, order_id):
                continue
            db.add(Order(
                order_id=order_id, customer_id=DEMO_CUSTOMER, product=product,
                order_date=now - timedelta(days=6), status=status,
                payment_status=payment, expected_delivery=now + timedelta(days=days),
                tracking_number=f"TRK{order_id}" if status in ("Shipped", "In Transit", "Delivered") else None,
                refund_status=refund,
            ))
    print("Telegram demo account seeded: orders 20001–20007.")


if __name__ == "__main__":
    seed_demo()
