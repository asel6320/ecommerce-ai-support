from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.services.support_service import process_customer_message
from app.routers.security import require_api_key

router = APIRouter(prefix="/support", tags=["Customer Support"], dependencies=[Depends(require_api_key)])


class SupportRequest(BaseModel):
    order_id: str | None = Field(default=None, max_length=20)
    telegram_user_id: int = Field(gt=0)
    customer_message: str = Field(min_length=1, max_length=2000)


@router.post("/analyze")
def analyze_support_request(request: SupportRequest, context: Request,
                            db: Session = Depends(get_db)):
    return process_customer_message(
        db=db, order_id=request.order_id, telegram_user_id=request.telegram_user_id,
        customer_message=request.customer_message, model=context.app.state.model,
    )
