"""Human review queue. It is accessible only through the authenticated internal API."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.database.models import SupportTicket, TicketMessage
from app.routers.security import require_api_key
from app.database.seed_demo import DEMO_CUSTOMER

router = APIRouter(prefix="/operator", tags=["Operator"], dependencies=[Depends(require_api_key)])


@router.get("/tickets")
def list_tickets(db: Session = Depends(get_db)):
    tickets = db.scalars(select(SupportTicket).where(
        SupportTicket.ticket_status == "Escalated").order_by(SupportTicket.ticket_id.desc()).limit(20)).all()
    return {"tickets": [
        {"ticket_id": t.ticket_id, "order_id": t.order_id, "category": t.category, "priority": t.priority,
         "reason": t.resolution, "message": next((m.message_text for m in t.messages if m.sender_type == "Customer"), "")}
        for t in tickets
    ]}


@router.get("/tickets/{ticket_id}/target")
def get_target(ticket_id: int, db: Session = Depends(get_db)):
    ticket = db.get(SupportTicket, ticket_id)
    if not ticket or not ticket.escalation or ticket.ticket_status != "Escalated":
        raise HTTPException(status_code=404, detail="Open escalated ticket not found")
    target = ticket.customer.telegram_user_id
    if not target or not ticket.customer.is_active or ticket.customer.customer_id != DEMO_CUSTOMER:
        raise HTTPException(status_code=409, detail="Customer is unavailable")
    return {"telegram_user_id": target}


class OperatorReply(BaseModel):
    text: str = Field(min_length=1, max_length=2000)


@router.post("/tickets/{ticket_id}/reply")
def record_reply(ticket_id: int, request: OperatorReply, db: Session = Depends(get_db)):
    ticket = db.get(SupportTicket, ticket_id)
    if not ticket or not ticket.escalation or ticket.ticket_status != "Escalated":
        raise HTTPException(status_code=404, detail="Open escalated ticket not found")
    db.add(TicketMessage(ticket_id=ticket.ticket_id, sender_type="Operator", message_text=request.text))
    ticket.ticket_status = "Operator Responded"
    db.commit()
    return {"success": True}
