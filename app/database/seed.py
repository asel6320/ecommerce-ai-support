
from datetime import datetime, timedelta, timezone

from app.database.connection import SessionLocal
from app.database.models import Customer, Order


def seed_database():

    db = SessionLocal()

    try:
        # 1. Create 10 customers
        for i in range(1, 11):

            customer_id = f"C{i:03d}"

            if not db.get(Customer, customer_id):

                db.add(Customer(
                    customer_id=customer_id,
                    telegram_user_id=900000000 + i,
                    name=f"Customer {i}",
                    email=f"customer{i}@example.com"
                ))

        db.flush()

        # 2. Products
        products = [
            "Wireless Headphones",
            "Smart Watch",
            "Bluetooth Speaker",
            "Laptop Stand",
            "Mechanical Keyboard",
            "Wireless Mouse",
            "USB Hub",
            "Phone Case"
        ]

        # 3. Order scenarios
        # status, payment, delivery offset, refund status

        scenarios = [
            ("Pending", "Paid", 2, "None"),
            ("Processing", "Paid", 3, "None"),
            ("Shipped", "Paid", 1, "None"),
            ("In Transit", "Paid", -3, "None"),
            ("Delivered", "Paid", -2, "None"),
            ("Cancelled", "Refunded", -1, "Completed"),
            ("Returned", "Refunded", -4, "Completed"),
            ("Pending", "Pending", 3, "None"),
            ("In Transit", "Paid", -1, "None"),
            ("Delivered", "Paid", -1, "None"),

            ("In Transit", "Paid", -5, "None"),
            ("Processing", "Paid", 4, "None"),
            ("Shipped", "Paid", 2, "None"),
            ("Delivered", "Paid", -3, "None"),
            ("Cancelled", "Refunded", -2, "Completed"),
            ("Pending", "Failed", 1, "None"),
            ("Returned", "Refunded", -5, "Completed"),
            ("In Transit", "Paid", 0, "None"),
            ("Processing", "Paid", 5, "None"),
            ("Delivered", "Paid", -4, "None"),

            ("Shipped", "Paid", 1, "None"),
            ("In Transit", "Paid", -2, "None"),
            ("Pending", "Pending", 2, "None"),
            ("Delivered", "Paid", -1, "None"),
            ("Cancelled", "Refunded", -3, "Pending"),
            ("Processing", "Paid", 3, "None"),
            ("Returned", "Refunded", -6, "Pending"),
            ("In Transit", "Paid", -4, "None"),
            ("Shipped", "Paid", 2, "None"),
            ("Delivered", "Paid", -5, "None"),

            ("Pending", "Paid", 1, "None"),
            ("Processing", "Paid", 2, "None"),
            ("In Transit", "Paid", -6, "None"),
            ("Delivered", "Paid", -2, "None"),
            ("Cancelled", "Failed", -1, "None"),
            ("Shipped", "Paid", 3, "None"),
            ("Returned", "Refunded", -3, "Completed"),
            ("Pending", "Pending", 4, "None"),
            ("In Transit", "Paid", -2, "None"),
            ("Delivered", "Paid", -3, "None"),
        ]

        # 4. Insert orders
        now = datetime.now(timezone.utc)

        for i, scenario in enumerate(scenarios, start=1):

            order_id = str(10000 + i)

            if db.get(Order, order_id):
                continue

            status, payment, delivery_offset, refund = scenario

            customer_number = ((i - 1) % 10) + 1

            order = Order(
                order_id=order_id,

                customer_id=f"C{customer_number:03d}",

                product=products[(i - 1) % len(products)],

                order_date=now - timedelta(days=10 + i % 15),

                status=status,

                payment_status=payment,

                expected_delivery=(
                    now + timedelta(days=delivery_offset)
                ),

                tracking_number=(
                    f"TRK{order_id}"
                    if status in ["Shipped", "In Transit", "Delivered"]
                    else None
                ),

                refund_status=refund
            )

            db.add(order)

        db.commit()

        print("Database seeded successfully!")
        print("Customers:", db.query(Customer).count())
        print("Orders:", db.query(Order).count())

    except Exception as error:

        db.rollback()
        print("Error:", error)
        raise

    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
