
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.services.order_tools import get_order_by_id
from app.routers.security import require_api_key

router = APIRouter(
    prefix="/orders",
    tags=["Orders"],
    dependencies=[Depends(require_api_key)]
)


@router.get("/{order_id}")
def search_order(
    order_id: str,
    telegram_user_id: int,
    db: Session = Depends(get_db)
):

    result = get_order_by_id(
        db=db,
        order_id=order_id,
        telegram_user_id=telegram_user_id
    )

    if not result["found"]:
        raise HTTPException(
            status_code=404,
            detail="Order not found or access denied"
        )

    return result
