
import time

from sqlalchemy.orm import Session

from app.database.models import (
    Customer,
    Order,
    ToolCallLog
)


def get_order_by_id(
    db: Session,
    order_id: str,
    telegram_user_id: int,
    ticket_id: int | None = None
):

    start_time = time.perf_counter()

    # 1. Find the customer
    customer = db.query(Customer).filter(
        Customer.telegram_user_id == telegram_user_id,
        Customer.is_active.is_(True)
    ).first()

    # 2. Search for the order belonging to this customer
    order = None

    if customer:

        order = db.query(Order).filter(
            Order.order_id == str(order_id),
            Order.customer_id == customer.customer_id
        ).first()

    # 3. Calculate execution time
    execution_time = int(
        (time.perf_counter() - start_time) * 1000
    )

    # 4. Record the tool call
    log = ToolCallLog(
        ticket_id=ticket_id,
        customer_id=customer.customer_id if customer else None,
        tool_name="get_order_by_id",
        order_id=str(order_id),
        success=order is not None,
        execution_time_ms=execution_time
    )

    db.add(log)
    if ticket_id is None:
        db.commit()
    else:
        db.flush()

    # 5. Return result
    if not order:

        return {
            "found": False,
            "message": "Order not found or access denied."
        }

    return {
        "found": True,
        "order": {
            "order_id": order.order_id,
            "product": order.product,
            "status": order.status,
            "payment_status": order.payment_status,
            "expected_delivery": (
                order.expected_delivery.isoformat()
                if order.expected_delivery else None
            ),
            "tracking_number": order.tracking_number,
            "refund_status": order.refund_status
        }
    }
