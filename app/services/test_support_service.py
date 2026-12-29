
from app.database.connection import SessionLocal
from app.services.support_service import process_customer_message

db = SessionLocal()

try:

    result = process_customer_message(
        db=db,
        order_id="10005",
        telegram_user_id=900000005,
        customer_message="My order says delivered but I never received it!"
    )

    print(result)

finally:
    db.close()
