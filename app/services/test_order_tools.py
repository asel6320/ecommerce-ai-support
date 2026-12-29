
from app.database.connection import SessionLocal
from app.services.order_tools import get_order_by_id


db = SessionLocal()

try:

    # Correct customer
    result = get_order_by_id(
        db=db,
        order_id="10001",
        telegram_user_id=900000001
    )

    print("\nCORRECT CUSTOMER:")
    print(result)

    # Wrong customer
    result = get_order_by_id(
        db=db,
        order_id="10001",
        telegram_user_id=900000002
    )

    print("\nWRONG CUSTOMER:")
    print(result)

    # Non-existing order
    result = get_order_by_id(
        db=db,
        order_id="99999",
        telegram_user_id=900000001
    )

    print("\nNON-EXISTING ORDER:")
    print(result)

finally:
    db.close()
