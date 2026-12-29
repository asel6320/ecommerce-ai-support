
import json
import random
from pathlib import Path
from collections import Counter, defaultdict

random.seed(42)

SOURCE = Path("data/ecommerce_1000.jsonl")
OUTPUT = Path("data/final")

OUTPUT.mkdir(parents=True, exist_ok=True)

CATEGORIES = {
    "Delivery",
    "Refund",
    "Payment",
    "Cancellation",
    "Product Issue",
    "Warranty",
    "Account",
    "Other"
}

PRIORITIES = {"Low", "Medium", "High", "Critical"}
SENTIMENTS = {"Positive", "Neutral", "Negative"}

REQUIRED_FIELDS = {
    "scenario_id",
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


# 1. Load dataset

with open(SOURCE, encoding="utf-8") as f:
    data = [
        json.loads(line)
        for line in f
        if line.strip()
    ]

print("\n========== DATASET VALIDATION ==========")
print("Total examples:", len(data))

assert len(data) == 1000, "Expected 1000 examples"


# 2. Validate dataset

used_messages = set()
errors = []

for i, example in enumerate(data):

    missing = REQUIRED_FIELDS - example.keys()

    if missing:
        errors.append(f"Row {i}: Missing fields {missing}")
        continue

    message = example["customer_message"].strip()

    if not message:
        errors.append(f"Row {i}: Empty customer message")

    if message in used_messages:
        errors.append(f"Row {i}: Duplicate message")

    used_messages.add(message)

    if example["category"] not in CATEGORIES:
        errors.append(f"Row {i}: Invalid category")

    if example["priority"] not in PRIORITIES:
        errors.append(f"Row {i}: Invalid priority")

    if example["sentiment"] not in SENTIMENTS:
        errors.append(f"Row {i}: Invalid sentiment")

    if not isinstance(example["tool_required"], bool):
        errors.append(f"Row {i}: Invalid tool_required")

    if not isinstance(example["escalation"], bool):
        errors.append(f"Row {i}: Invalid escalation")

    if not example["ideal_response"].strip():
        errors.append(f"Row {i}: Empty ideal response")

    if example["tool_required"] != (
        example["order_id"] is not None
    ):
        errors.append(
            f"Row {i}: Tool requirement and order ID mismatch"
        )

    if example["order_id"] is not None:
        if not str(example["order_id"]).startswith("SYN-"):
            errors.append(f"Row {i}: Invalid synthetic order ID")

    if example["escalation"]:
        action = example["recommended_action"]

        if not (
            action.startswith("escalate_")
            or action == "human_escalation"
        ):
            errors.append(f"Row {i}: Invalid escalation action")


if errors:

    print("\nValidation errors:")

    for error in errors:
        print(error)

    raise SystemExit("Dataset validation failed.")

print("Unique messages:", len(used_messages))
print("Validation errors: 0")
print("Dataset validation passed!")


# 3. Group examples by category and scenario

groups = defaultdict(lambda: defaultdict(list))

for example in data:

    category = example["category"]
    scenario_id = example["scenario_id"]

    groups[category][scenario_id].append(example)


# 4. Create balanced splits

splits = {
    "train": [],
    "validation": [],
    "test": []
}

for category in sorted(groups):

    scenarios = list(groups[category].keys())

    assert len(scenarios) == 5, (
        f"{category}: Expected 5 scenarios"
    )

    for scenario in scenarios:
        assert len(groups[category][scenario]) == 25

    random.shuffle(scenarios)

    train_scenarios = scenarios[:3]
    validation_scenarios = scenarios[3:4]
    test_scenarios = scenarios[4:5]

    for scenario in train_scenarios:
        splits["train"].extend(groups[category][scenario])

    for scenario in validation_scenarios:
        splits["validation"].extend(groups[category][scenario])

    for scenario in test_scenarios:
        splits["test"].extend(groups[category][scenario])


# 5. Verify split sizes

assert len(splits["train"]) == 600
assert len(splits["validation"]) == 200
assert len(splits["test"]) == 200


# 6. Check scenario leakage

scenario_sets = {
    name: {
        example["scenario_id"]
        for example in examples
    }
    for name, examples in splits.items()
}

assert scenario_sets["train"].isdisjoint(
    scenario_sets["validation"]
)

assert scenario_sets["train"].isdisjoint(
    scenario_sets["test"]
)

assert scenario_sets["validation"].isdisjoint(
    scenario_sets["test"]
)

print("\nNo scenario leakage detected.")


# 7. Save JSONL files

for name, examples in splits.items():

    random.shuffle(examples)

    path = OUTPUT / f"{name}.jsonl"

    with open(path, "w", encoding="utf-8") as f:

        for example in examples:
            f.write(
                json.dumps(example, ensure_ascii=False) + "\n"
            )


# 8. Print final statistics

print("\n========== FINAL DATASET ==========")

for name, examples in splits.items():

    print(f"\n{name.upper()}")
    print("Examples:", len(examples))
    print("Scenarios:", len(scenario_sets[name]))

    print("Categories:")

    for category, count in sorted(
        Counter(x["category"] for x in examples).items()
    ):
        print(f"  {category}: {count}")

    print("Priorities:", dict(
        Counter(x["priority"] for x in examples)
    ))

    print("Sentiments:", dict(
        Counter(x["sentiment"] for x in examples)
    ))

    print("Tool required:", dict(
        Counter(x["tool_required"] for x in examples)
    ))

    print("Escalation:", dict(
        Counter(x["escalation"] for x in examples)
    ))

print("\n========== SUCCESS ==========")
print("Train:", len(splits["train"]))
print("Validation:", len(splits["validation"]))
print("Test:", len(splits["test"]))
print("Total:", sum(len(x) for x in splits.values()))
print("Saved to:", OUTPUT)
print("Dataset preparation successful!")
