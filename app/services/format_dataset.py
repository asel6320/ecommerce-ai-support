
import json
from pathlib import Path

INPUT_DIR = Path("data/splits")
OUTPUT_DIR = Path("data/qwen_format")

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def format_example(example):

    prompt = f"""
You are an AI E-commerce Customer Support Manager.

Analyze the customer's message and produce a structured decision.

Customer message:
{example['customer_message']}

Order ID:
{example['order_id']}

Return a JSON object containing:
category, priority, sentiment, recommended_action,
tool_required, escalation, ideal_response.

Rules:
- Never invent order information.
- Request database lookup when order information is needed.
- Escalate delivered-but-not-received disputes.
- Never promise an unverified refund or cancellation.
- ideal_response must contain only the customer-facing answer.
"""

    response = {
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
                "role": "user",
                "content": prompt.strip()
            },
            {
                "role": "assistant",
                "content": json.dumps(
                    response,
                    ensure_ascii=False
                )
            }
        ]
    }


def process_file(filename):

    input_path = INPUT_DIR / filename
    output_path = OUTPUT_DIR / filename

    with open(input_path, "r", encoding="utf-8") as file:
        examples = [
            json.loads(line)
            for line in file
            if line.strip()
        ]

    formatted = [
        format_example(example)
        for example in examples
    ]

    with open(output_path, "w", encoding="utf-8") as file:
        for example in formatted:
            file.write(
                json.dumps(example, ensure_ascii=False) + "\n"
            )

    print(f"{filename}: {len(formatted)} examples formatted")


if __name__ == "__main__":

    for filename in [
        "train.jsonl",
        "validation.jsonl",
        "test.jsonl"
    ]:
        process_file(filename)

    print("Qwen formatting completed!")
