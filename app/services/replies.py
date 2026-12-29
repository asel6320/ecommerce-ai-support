"""Customer-facing text built from facts, not from invented company policy."""
from datetime import datetime, timezone


def response_candidates(order, action, escalate, category):
    ref = order["order_id"]
    status = order["status"]
    facts = f"Order #{ref} ({order['product']}) is recorded as {status}."
    if escalate:
        detail = ("I'm sorry about this issue. Our support team needs to investigate it; "
                  "your case has been added to the operator queue.")
        return [f"{facts} {detail}", f"{detail} {facts}"]
    if action == "check_cancellation_eligibility":
        detail = ("The current order status is eligible for a cancellation review. "
                  "Cancellation has not been performed.")
    elif action == "inform_already_cancelled":
        detail = "The database already shows this order as cancelled. No new cancellation is needed."
    elif action in {"inform_refund_completed", "check_refund_status"}:
        refund = order["refund_status"]
        detail = f"Recorded refund status: {refund}. "
        if refund == "Completed":
            detail += "This confirms the recorded refund status, not when funds will appear in your account."
        elif refund == "Pending":
            detail += "The refund has not been marked completed."
        else:
            detail += "No completed refund is recorded."
    elif action == "provide_payment_information":
        detail = f"Recorded payment status: {order['payment_status']}."
    elif action == "investigate_product_issue":
        detail = "I'm sorry about the product issue. Please describe what happens when you try to use it."
    elif action == "check_warranty_policy":
        detail = "Please describe the problem; warranty coverage has not yet been verified."
    elif action == "provide_delivery_update":
        detail = ""
        if status in ("In Transit", "Shipped", "Pending", "Processing") and order.get("expected_delivery"):
            eta = datetime.fromisoformat(order["expected_delivery"])
            detail = f"Recorded expected delivery date: {eta.date().isoformat()}."
            if eta.tzinfo is None:
                eta = eta.replace(tzinfo=timezone.utc)
            if eta < datetime.now(timezone.utc):
                detail += " That estimated date has passed. I'm sorry about the delay."
        if order.get("tracking_number"):
            detail += f" Tracking reference: {order['tracking_number']}."
        detail = detail.strip() or "This is the latest status recorded in the database."
    else:
        detail = f"Recorded payment status: {order['payment_status']}."
    return [f"{facts} {detail}", f"{detail} {facts}"]


def response_without_order(category, message, order_needed, escalation):
    text = message.lower()
    if escalation:
        return ("I'm sorry about this issue. Your case has been added to our support operator queue."
                + (" If you have an order number, please share it with the operator." if order_needed else ""))
    if order_needed:
        return "Could you please share your five-digit order number so I can check the current information?"
    if category == "Account" and ("password" in text or "log in" in text or "login" in text):
        return "Please try the Forgot Password option on the login page. If that does not work, tell me what error you see."
    if category == "Payment":
        return "I can help with payment questions. Which payment method are you asking about? Supported methods need to be verified."
    if category == "Other" and "gift" in text:
        return "I don't have verified information about gift wrapping. Please check the options at checkout or contact support."
    return "I'd be happy to help. Could you share a little more detail about your question?"
