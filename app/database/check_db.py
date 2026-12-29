
from app.database.connection import SessionLocal
from app.database.models import Customer, Order

db = SessionLocal()

try:
    print("CUSTOMERS:", db.query(Customer).count())
    print("ORDERS:", db.query(Order).count())

    orders = db.query(Order).limit(10).all()

    for order in orders:
        print(
            order.order_id,
            order.customer_id,
            order.product,
            order.status,
            order.payment_status
        )

finally:
    db.close()
