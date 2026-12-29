"""Agent orchestration: model -> authorized tool -> business rules -> verified reply."""
import re
from sqlalchemy import select

from app.database.models import Customer, SupportTicket, TicketMessage
from app.services.ai_model import get_support_model
from app.services.business_rules import (
    analyze_order_situation, delivery_dispute, payment_dispute,
    cancellation_request, refund_request, normalized,
)
from app.services.order_tools import get_order_by_id
from app.services.replies import response_candidates, response_without_order

ORDER_PATTERN = re.compile(r"(?<!\d)\d{5}(?!\d)")


def process_customer_message(db, order_id=None, telegram_user_id=None,
                             customer_message="", *, model=None):
    customer = db.scalar(select(Customer).where(
        Customer.telegram_user_id == telegram_user_id, Customer.is_active.is_(True)))
    if customer is None:
        return {"success": False, "reply": "Please enroll in the private demo using /start first."}

    message = customer_message.strip()
    supplied = str(order_id).strip() if order_id is not None else None
    references = set(ORDER_PATTERN.findall(message))
    if supplied and ORDER_PATTERN.fullmatch(supplied):
        references.add(supplied)
    ambiguous = len(references) > 1 or bool(supplied and not ORDER_PATTERN.fullmatch(supplied))
    order_ref = next(iter(references)) if len(references) == 1 and not ambiguous else None

    if model is None:
        model = get_support_model()

    model_failed = False
    try:
        analysis = model.classify(message, order_ref)
        predicted = analysis.model_dump()
    except Exception as exc:
        # Do not expose generated text, exception details, or secrets to a customer.
        print(f"Classification fallback: {type(exc).__name__}", flush=True)
        model_failed = True
        predicted = {
            "category": "Other", "priority": "High", "sentiment": "Neutral",
            "recommended_action": "human_escalation", "tool_required": False,
            "escalation": True, "ideal_response": "",
        }

    category = predicted["category"]
    # Conservative safeguards for clearly stated high-risk intents.
    if payment_dispute(message):
        category = "Payment"
    elif refund_request(message):
        category = "Refund"
    elif cancellation_request(message):
        category = "Cancellation"
    elif delivery_dispute(message) or any(x in normalized(message) for x in ("where is my order", "track my order", "order status")):
        category = "Delivery"

    priority = predicted["priority"]
    escalation = bool(predicted["escalation"] or model_failed or payment_dispute(message))
    reason = ("Classification unavailable; operator review required." if model_failed
              else "Customer reports a payment discrepancy." if payment_dispute(message)
              else "Model recommended human review." if escalation else None)
    if payment_dispute(message):
        priority = "Critical"

    order_related = category in {"Delivery", "Refund", "Cancellation", "Product Issue", "Warranty"}
    payment_related = category == "Payment" and any(x in normalized(message) for x in
                         ("charged", "declined", "receipt", "transaction", "failed", "payment status"))
    need_order = bool(order_related or payment_related or predicted["tool_required"] or
                      (order_ref and category not in {"Account", "Other"}))
    if ambiguous:
        need_order = True

    ticket = SupportTicket(
        customer_id=customer.customer_id, category=category,
        priority=priority, sentiment=predicted["sentiment"],
        recommended_action=predicted["recommended_action"], escalation=escalation,
        ticket_status="Open",
    )
    db.add(ticket)
    db.flush()
    db.add(TicketMessage(ticket_id=ticket.ticket_id, sender_type="Customer", message_text=message))

    latest_order = None
    tool_called = False
    found = False
    needs_order_id = False
    used_second_model = False
    second_fallback = False
    action = predicted["recommended_action"]

    if ambiguous:
        action = "request_single_order_number"
        needs_order_id = True
        reply = "Please provide just one five-digit order number so I can check the correct order."
    elif need_order and order_ref:
        tool_called = True
        result = get_order_by_id(db=db, order_id=order_ref,
                                 telegram_user_id=telegram_user_id, ticket_id=ticket.ticket_id)
        found = result["found"]
        if found:
            latest_order = result["order"]
            ticket.order_id = latest_order["order_id"]  # only an authorized, existing order
            decision = analyze_order_situation(latest_order, message, category)
            action = decision["action"]
            if decision["escalation"]:
                escalation = True
                reason = decision.get("reason") or reason
                if latest_order["status"] == "Delivered" and category == "Delivery":
                    priority = "Critical"
            if escalation and not decision["escalation"]:
                action = "human_escalation"
            candidates = response_candidates(latest_order, action, escalation, category)
        else:
            action = "request_order_number"
            needs_order_id = True
            candidates = [
                "I couldn't find that order for your account. Please check the order number.",
                "Please double-check the order number. I couldn't verify it for your account.",
            ]
            if escalation:
                candidates = [x + " Your case has also been added to the operator queue." for x in candidates]
        # A second request is made even for a failed lookup. The model can select
        # a verified reply, but cannot add facts outside the generated candidates.
        try:
            choice = model.select_reply(message, latest_order,
                                        {"action": action, "escalation": escalation, "found": found},
                                        candidates)
            if type(choice) is not int or choice not in range(len(candidates)):
                raise ValueError("Invalid choice")
            reply = candidates[choice]
            used_second_model = True
        except Exception as exc:
            print(f"Grounded response fallback: {type(exc).__name__}", flush=True)
            reply = candidates[0]
            second_fallback = True
    else:
        if category == "Delivery" and "delivered" in normalized(message) and delivery_dispute(message):
            escalation = True
            priority = "Critical"
            reason = "Customer reports delivered-but-not-received."
        needs_order_id = need_order and not order_ref
        action = "human_escalation" if escalation else "request_order_number" if needs_order_id else action
        reply = response_without_order(category, message, needs_order_id, escalation)

    if escalation:
        if reason is None:
            reason = "Operator review required."
        if ambiguous:
            reply += " Your case has also been added to the operator queue."
        ticket.ticket_status = "Escalated"
        ticket.resolution = reason
        if action not in {"escalate_payment_discrepancy", "human_escalation"}:
            action = "human_escalation"
    elif needs_order_id:
        ticket.ticket_status = "Awaiting Customer"
    else:
        ticket.ticket_status = "Answered"  # not proof that the underlying issue is resolved

    ticket.priority = priority
    ticket.recommended_action = action
    ticket.escalation = escalation
    db.add(TicketMessage(ticket_id=ticket.ticket_id, sender_type="Assistant", message_text=reply))
    db.commit()

    return {
        "success": True, "reply": reply, "ticket_id": ticket.ticket_id,
        "needs_order_id": needs_order_id, "escalation": escalation,
        # Internal API fields: Telegram sends only reply to customers.
        "analysis": {"category": category, "priority": priority,
                     "sentiment": predicted["sentiment"], "recommended_action": action,
                     "tool_required": need_order, "escalation": escalation},
        "model_analysis": predicted, "model_fallback": model_failed,
        "order_lookup": {"called": tool_called, "found": found},
        "second_model_request": tool_called,
        "second_model_selected": used_second_model,
        "second_model_fallback": second_fallback,
    }
