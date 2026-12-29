
import json
from pathlib import Path
from collections import Counter

PATH = Path("data/ecommerce_expanded.jsonl")

def main():

    with open(PATH, encoding="utf-8") as f:
        data = [json.loads(line) for line in f if line.strip()]

    messages = [x["customer_message"].strip().lower() for x in data]

    categories = Counter(x["category"] for x in data)
    priorities = Counter(x["priority"] for x in data)
    sentiments = Counter(x["sentiment"] for x in data)
    actions = Counter(x["recommended_action"] for x in data)

    escalation_errors = [
        x for x in data
        if x["recommended_action"] in {
            "escalate_delivery_dispute",
            "escalate_payment_discrepancy",
            "escalate_refund_discrepancy",
            "human_escalation",
            "escalate_account_access"
        } and not x["escalation"]
    ]

    duplicates = len(messages) - len(set(messages))

    print("\n========== DATASET AUDIT ==========")
    print("Total examples:", len(data))
    print("Unique messages:", len(set(messages)))
    print("Duplicate messages:", duplicates)

    print("\nCategories:")
    for k, v in sorted(categories.items()):
        print(k, ":", v)

    print("\nPriorities:", dict(priorities))
    print("Sentiments:", dict(sentiments))

    print("\nTop actions:")
    for k, v in actions.most_common(10):
        print(k, ":", v)

    print("\nEscalation errors:", len(escalation_errors))

    print("\nSample examples:")
    for example in data[:5]:
        print(json.dumps(example, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
