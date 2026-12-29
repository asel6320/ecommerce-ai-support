
import json
from pathlib import Path

DATASET_PATH = Path("data/ecommerce_support.jsonl")


def validate_business_logic():

    errors = []

    with open(DATASET_PATH, "r", encoding="utf-8") as file:

        for line_number, line in enumerate(file, start=1):

            if not line.strip():
                continue

            example = json.loads(line)

            message = example["customer_message"].lower()
            category = example["category"]
            action = example["recommended_action"]
            escalation = example["escalation"]
            tool_required = example["tool_required"]

            # Delivered but not received must escalate
            delivery_dispute = (
                "delivered" in message
                and any(phrase in message for phrase in [
                    "never received",
                    "not received",
                    "didn't receive",
                    "did not receive",
                    "not delivered",
                    "can't find the package"
                ])
            )

            if delivery_dispute and not escalation:
                errors.append(
                    f"Line {line_number}: Delivery dispute must escalate"
                )

            if delivery_dispute and action != "escalate_delivery_dispute":
                errors.append(
                    f"Line {line_number}: Incorrect delivery dispute action"
                )

            # Order-related questions should use database lookup
            if example["order_id"] is not None and not tool_required:
                errors.append(
                    f"Line {line_number}: Order-related example requires tool"
                )

            # Escalation should have an appropriate action
            if escalation and action not in [
                "escalate_delivery_dispute",
                "investigate_payment_discrepancy",
                "investigate_refund_discrepancy",
                "escalate_refund_discrepancy"
            ]:
                errors.append(
                    f"Line {line_number}: Check escalation action"
                )

    print("\n========== BUSINESS LOGIC VALIDATION ==========")

    print("Errors:", len(errors))

    for error in errors:
        print("ERROR:", error)

    if not errors:
        print("All checked business rules passed!")

    return len(errors) == 0


if __name__ == "__main__":
    validate_business_logic()
