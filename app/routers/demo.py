"""Private demo enrollment. A one-time notebook secret binds synthetic orders to a real Telegram ID."""
import os
import secrets
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.database.models import Customer, Order
from app.database.seed_demo import DEMO_CUSTOMER
from app.routers.security import require_api_key

router = APIRouter(prefix="/demo", tags=["Private Demo"], dependencies=[Depends(require_api_key)])


class EnrollRequest(BaseModel):
    code: str = Field(min_length=1, max_length=128)
    telegram_user_id: int = Field(gt=0)


@router.post("/enroll")
def enroll(request: EnrollRequest, db: Session = Depends(get_db)):
    expected = os.environ.get("DEMO_ENROLL_CODE", "")
    if not expected or not secrets.compare_digest(request.code, expected):
        raise HTTPException(status_code=403, detail="Invalid enrollment code")
    customer = db.scalar(select(Customer).where(Customer.customer_id == DEMO_CUSTOMER).with_for_update())
    if not customer:
        raise HTTPException(status_code=503, detail="Demo data are not initialized")
    if customer.telegram_user_id not in (None, request.telegram_user_id):
        raise HTTPException(status_code=409, detail="Demo account already enrolled")
    existing = db.scalar(select(Customer).where(Customer.telegram_user_id == request.telegram_user_id))
    if existing and existing.customer_id != DEMO_CUSTOMER:
        raise HTTPException(status_code=409, detail="Telegram ID already belongs to another synthetic customer")
    customer.telegram_user_id = request.telegram_user_id
    db.commit()
    return {"success": True}


@router.get("/orders")
def list_orders(telegram_user_id: int, db: Session = Depends(get_db)):
    customer = db.scalar(select(Customer).where(
        Customer.telegram_user_id == telegram_user_id, Customer.is_active.is_(True),
        Customer.customer_id == DEMO_CUSTOMER))
    if not customer:
        raise HTTPException(status_code=403, detail="Enroll first")
    orders = db.scalars(select(Order).where(Order.customer_id == customer.customer_id).order_by(Order.order_id)).all()
    return {"orders": [{"order_id": o.order_id, "product": o.product} for o in orders]}
