
import json

from pathlib import Path
from app.database.connection import SessionLocal
from app.database.models import Order


DATASET_PATH = Path("data/ecommerce_support.jsonl")


def check_orders():

    db = SessionLocal()

    try:
        checked = 0
        missing_orders = []

        with open(DATASET_PATH, "r", encoding="utf-8") as file:

            for line_number, line in enumerate(file, start=1):

                if not line.strip():
                    continue

                example = json.loads(line)

                order_id = example["order_id"]

                if order_id is None:
                    continue

                order = db.get(Order, str(order_id))

                checked += 1

                if order is None:

                    missing_orders.append(order_id)

                    print(
                        f"Line {line_number}: "
                        f"Order {order_id} NOT FOUND"
                    )

                else:

                    print(
                        f"Line {line_number}: "
                        f"Order {order_id} | "
                        f"Database status: {order.status} | "
                        f"Category: {example['category']}"
                    )

        print("\n========== RESULTS ==========")
        print("Orders checked:", checked)
        print("Missing orders:", len(missing_orders))

        if not missing_orders:
            print("All referenced orders exist in PostgreSQL!")

    finally:
        db.close()


if __name__ == "__main__":
    check_orders()
