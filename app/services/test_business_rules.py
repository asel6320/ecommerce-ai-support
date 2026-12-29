
from app.services.business_rules import analyze_order_situation


# Test 1: Delivered but not received
order = {
    "status": "Delivered",
    "refund_status": "None"
}

result = analyze_order_situation(
    order,
    "My order was marked delivered but I never received it!"
)

print("TEST 1:", result)


# Test 2: Cancellation
order = {
    "status": "Processing",
    "refund_status": "None"
}

result = analyze_order_situation(
    order,
    "I want to cancel my order"
)

print("TEST 2:", result)


# Test 3: Refund completed
order = {
    "status": "Cancelled",
    "refund_status": "Completed"
}

result = analyze_order_situation(
    order,
    "Where is my refund?"
)

print("TEST 3:", result)
