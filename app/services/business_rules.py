"""Deterministic policy and safety rules for the synthetic shop."""
import re


def normalized(message):
    return message.lower().replace("’", "'").replace("–", "-")


def delivery_dispute(message):
    text = normalized(message)
    phrases = (
        "not received", "never received", "didn't receive", "did not receive",
        "never arrived", "not delivered", "haven't received", "hasn't arrived",
        "has not arrived", "didn't arrive", "did not arrive", "still waiting",
        "not arrived", "missing package", "never got", "haven't got",
        "didn't get", "package is missing",
    )
    return any(x in text for x in phrases)


def payment_dispute(message):
    text = normalized(message)
    return any(x in text for x in (
        "charged twice", "charged me twice", "double charged", "double charge",
        "duplicate charge", "charged two times", "two charges", "unauthorized charge",
        "charged again", "paid twice", "payment deducted twice",
    )) or bool(re.search(r"charg(?:e|ed).{0,35}(?:twice|two times)", text))


def cancellation_request(message, category=None):
    text = normalized(message)
    return category == "Cancellation" or bool(re.search(r"\bcancel(?:led|ed|lation|ling)?\b", text))


def refund_request(message, category=None):
    text = normalized(message)
    return category == "Refund" or "refund" in text or "money back" in text


def analyze_order_situation(order, customer_message, category=None):
    status = order["status"].strip().lower()

    if payment_dispute(customer_message):
        return {"action": "escalate_payment_discrepancy", "escalation": True,
                "reason": "Customer reports a disputed or duplicate payment."}

    if status == "delivered" and (
        delivery_dispute(customer_message) or
        (category == "Delivery" and any(p in normalized(customer_message)
                                        for p in ("where is", "where's", "where my")))
    ):
        return {"action": "human_escalation", "escalation": True,
                "reason": "Order is recorded as delivered but customer disputes or cannot locate it."}

    # A refund inquiry mentioning a cancelled order is not a new cancellation.
    if refund_request(customer_message, category):
        action = ("inform_refund_completed" if order["refund_status"] == "Completed"
                  else "check_refund_status")
        return {"action": action, "escalation": False}

    if cancellation_request(customer_message, category):
        if status == "cancelled":
            return {"action": "inform_already_cancelled", "escalation": False}
        if status in ("pending", "processing"):
            return {"action": "check_cancellation_eligibility", "escalation": False}
        return {"action": "human_escalation", "escalation": True,
                "reason": "Order is outside the demo pre-dispatch cancellation window."}

    if category == "Payment":
        return {"action": "provide_payment_information", "escalation": False}
    if category == "Product Issue":
        return {"action": "investigate_product_issue", "escalation": False}
    if category == "Warranty":
        return {"action": "check_warranty_policy", "escalation": False}
    if category == "Delivery" or status in ("shipped", "in transit"):
        return {"action": "provide_delivery_update", "escalation": False}
    return {"action": "provide_order_information", "escalation": False}
