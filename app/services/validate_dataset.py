
import json
from pathlib import Path

DATASET_PATH = Path("data/ecommerce_support.jsonl")

REQUIRED_FIELDS = {
    "customer_message",
    "order_id",
    "category",
    "priority",
    "sentiment",
    "recommended_action",
    "tool_required",
    "escalation",
    "ideal_response"
}

VALID_CATEGORIES = {
    "Delivery", "Refund", "Payment", "Cancellation",
    "Product Issue", "Warranty", "Account", "Other"
}

VALID_PRIORITIES = {"Low", "Medium", "High", "Critical"}

VALID_SENTIMENTS = {"Positive", "Neutral", "Negative"}


def validate_dataset():

    examples = []
    errors = []

    with open(DATASET_PATH, "r", encoding="utf-8") as file:

        for line_number, line in enumerate(file, start=1):

            try:
                example = json.loads(line)
            except json.JSONDecodeError as error:
                errors.append(f"Line {line_number}: Invalid JSON - {error}")
                continue

            missing = REQUIRED_FIELDS - example.keys()

            if missing:
                errors.append(
                    f"Line {line_number}: Missing fields {missing}"
                )
                continue

            if not example["customer_message"].strip():
                errors.append(f"Line {line_number}: Empty customer message")

            if not example["ideal_response"].strip():
                errors.append(f"Line {line_number}: Empty ideal response")

            if example["category"] not in VALID_CATEGORIES:
                errors.append(f"Line {line_number}: Invalid category")

            if example["priority"] not in VALID_PRIORITIES:
                errors.append(f"Line {line_number}: Invalid priority")

            if example["sentiment"] not in VALID_SENTIMENTS:
                errors.append(f"Line {line_number}: Invalid sentiment")

            if not isinstance(example["tool_required"], bool):
                errors.append(f"Line {line_number}: tool_required must be boolean")

            if not isinstance(example["escalation"], bool):
                errors.append(f"Line {line_number}: escalation must be boolean")

            examples.append(example)

    print("\n========== DATASET VALIDATION ==========")

    print("Total examples:", len(examples))

    print("Categories:")
    for category in VALID_CATEGORIES:
        count = sum(e["category"] == category for e in examples)
        print(f"  {category}: {count}")

    print("\nPriorities:")
    for priority in VALID_PRIORITIES:
        count = sum(e["priority"] == priority for e in examples)
        print(f"  {priority}: {count}")

    print("\nEscalations:", sum(e["escalation"] for e in examples))

    print("Tool required:", sum(e["tool_required"] for e in examples))

    print("\nErrors:", len(errors))

    for error in errors:
        print("ERROR:", error)

    if not errors:
        print("\nDataset structure is valid!")

    return len(errors) == 0


if __name__ == "__main__":
    validate_dataset()
