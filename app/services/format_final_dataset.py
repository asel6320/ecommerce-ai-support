
import json
from pathlib import Path

INPUT = Path("data/final")
OUTPUT = Path("data/huggingface")

OUTPUT.mkdir(parents=True, exist_ok=True)

SYSTEM_PROMPT = """
You are an AI customer support manager for an e-commerce company.

Analyze the customer message and return a valid JSON object.

Required fields:
- category
- priority
- sentiment
- recommended_action
- tool_required
- escalation
- ideal_response

Available categories:
Delivery, Refund, Payment, Cancellation,
Product Issue, Warranty, Account, Other.

Available priorities:
Low, Medium, High, Critical.

Available sentiments:
Positive, Neutral, Negative.

Business rules:
- Never invent order information.
- Use the order lookup tool when verified order information is required and an order reference is available.
- Never claim that a database lookup has succeeded before receiving the result.
- Escalate delivered-but-not-received disputes.
- Escalate payment discrepancies.
- Never promise an unverified refund or cancellation.
- Never reveal internal classification or technical details to customers.
- Keep customer-facing responses professional, concise and empathetic.
- Return JSON only.
""".strip()


def format_example(example):

    user_message = (
        f"Customer message: {example['customer_message']}\n"
        f"Order reference: {example['order_id'] or 'Not provided'}"
    )

    assistant_response = {
        "category": example["category"],
        "priority": example["priority"],
        "sentiment": example["sentiment"],
        "recommended_action": example["recommended_action"],
        "tool_required": example["tool_required"],
        "escalation": example["escalation"],
        "ideal_response": example["ideal_response"]
    }

    return {
        "messages": [
            {
                "role": "system",
                "content": SYSTEM_PROMPT
            },
            {
                "role": "user",
                "content": user_message
            },
            {
                "role": "assistant",
                "content": json.dumps(
                    assistant_response,
                    ensure_ascii=False
                )
            }
        ]
    }


def main():

    print("\n========== QWEN DATASET FORMATTING ==========")

    total = 0

    for split in ["train", "validation", "test"]:

        source = INPUT / f"{split}.jsonl"
        destination = OUTPUT / f"{split}.jsonl"

        with open(source, encoding="utf-8") as f:
            examples = [
                json.loads(line)
                for line in f
                if line.strip()
            ]

        formatted = [
            format_example(example)
            for example in examples
        ]

        with open(destination, "w", encoding="utf-8") as f:
            for example in formatted:
                f.write(
                    json.dumps(example, ensure_ascii=False)
                    + "\n"
                )

        total += len(formatted)

        print(f"{split}: {len(formatted)} examples")
        print(f"Saved to: {destination}")

    assert total == 1000

    print("\nTotal formatted examples:", total)
    print("Qwen chat formatting complete!")


if __name__ == "__main__":
    main()
