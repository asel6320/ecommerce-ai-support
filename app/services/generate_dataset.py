
import json
import random
from pathlib import Path

random.seed(42)

OUTPUT = Path("data/ecommerce_1000.jsonl")

# Each scenario:
# message, action, priority, sentiment, tool_required,
# escalation, ideal_response, needs_order

SCENARIOS = {
    "Delivery": [
        ("Where is my order?", "check_delivery_status", "Medium", "Neutral", True, False, "I'll check the latest delivery information for you.", True),
        ("My package is late and I am frustrated.", "check_delivery_status", "High", "Negative", True, False, "I'm sorry your package is delayed. I'll check its current status.", True),
        ("My order says delivered but I never received it.", "escalate_delivery_dispute", "Critical", "Negative", True, True, "I'm sorry you haven't received your package. I'll refer this case to our support team for investigation.", True),
        ("Thank you, my order arrived safely!", "acknowledge_delivery", "Low", "Positive", False, False, "We're happy your order arrived safely. Thank you for shopping with us!", False),
        ("Can you check whether my order has shipped?", "check_order_status", "Medium", "Neutral", True, False, "I'll check the current status of your order.", True),
    ],

    "Refund": [
        ("Where is my refund?", "check_refund_status", "High", "Negative", True, False, "I'm sorry for the wait. I'll check your refund status.", True),
        ("When will I get my money back?", "check_refund_status", "Medium", "Neutral", True, False, "I'll check the available refund information for you.", True),
        ("My refund amount is incorrect.", "escalate_refund_discrepancy", "Critical", "Negative", True, True, "I'm sorry about this discrepancy. I'll refer it to our support team for investigation.", True),
        ("Thank you for processing my refund.", "acknowledge_refund", "Low", "Positive", False, False, "You're welcome! Thank you for your patience.", False),
        ("I returned my product but the refund hasn't arrived.", "check_refund_status", "High", "Negative", True, False, "I'm sorry your refund hasn't arrived. I'll check its current status.", True),
    ],

    "Payment": [
        ("My payment failed. Can you check?", "check_payment_status", "Medium", "Negative", True, False, "I'll check the payment status recorded for your order.", True),
        ("My bank charged me twice!", "escalate_payment_discrepancy", "Critical", "Negative", True, True, "I'm sorry about the duplicate charge. Our support team needs to investigate this.", True),
        ("My bank shows a charge but my order says unpaid.", "escalate_payment_discrepancy", "Critical", "Negative", True, True, "I'm sorry about this payment discrepancy. I'll refer it for investigation.", True),
        ("What payment methods do you accept?", "provide_payment_information", "Low", "Neutral", False, False, "I'd be happy to explain the available payment methods.", False),
        ("Can I download my payment receipt?", "provide_payment_information", "Low", "Neutral", True, False, "I'll help you find your payment receipt.", True),
    ],

    "Cancellation": [
        ("I want to cancel my order.", "check_cancellation_eligibility", "Medium", "Neutral", True, False, "I'll check whether your order is eligible for cancellation.", True),
        ("I ordered the wrong item. Please help me cancel.", "check_cancellation_eligibility", "Medium", "Negative", True, False, "I'll check your order status before advising you about cancellation.", True),
        ("Please cancel my order before it ships!", "check_cancellation_eligibility", "High", "Negative", True, False, "I'll verify whether cancellation is still possible.", True),
        ("My order has already shipped. I want to cancel it.", "human_escalation", "High", "Negative", True, True, "I'll refer your cancellation request to our support team.", True),
        ("Can I cancel an order after placing it?", "check_cancellation_eligibility", "Low", "Neutral", True, False, "I'll help you check the cancellation conditions.", True),
    ],

    "Product Issue": [
        ("My product arrived damaged.", "request_product_evidence", "High", "Negative", True, False, "I'm sorry your product arrived damaged. Could you share a photo so we can investigate?", True),
        ("The product doesn't turn on.", "troubleshoot_product", "High", "Negative", True, False, "I'm sorry about the problem. Let's investigate the product issue.", True),
        ("I received the wrong product.", "investigate_wrong_item", "High", "Negative", True, False, "I'm sorry you received the wrong item. I'll help investigate.", True),
        ("Some accessories are missing from my package.", "investigate_missing_parts", "Medium", "Negative", True, False, "I'll help investigate the missing accessories.", True),
        ("My product stopped working after one day.", "investigate_product_issue", "High", "Negative", True, False, "I'm sorry about this problem. Let's investigate what happened.", True),
    ],

    "Warranty": [
        ("Is my product covered by warranty?", "check_warranty_policy", "Low", "Neutral", False, False, "I'll help explain our warranty conditions.", False),
        ("How long does the warranty last?", "provide_warranty_information", "Low", "Neutral", False, False, "Warranty duration depends on the product and its applicable conditions.", False),
        ("Can I repair my product under warranty?", "check_warranty_eligibility", "Medium", "Neutral", True, False, "I'll help check the applicable warranty conditions.", True),
        ("My product broke during the warranty period.", "investigate_warranty_claim", "High", "Negative", True, False, "I'm sorry about the problem. Let's review your warranty claim.", True),
        ("Where can I submit a warranty claim?", "provide_warranty_instructions", "Low", "Neutral", False, False, "I can guide you through the warranty claim process.", False),
    ],

    "Account": [
        ("I cannot log into my account.", "account_troubleshooting", "Medium", "Negative", False, False, "Let's work through the account login issue.", False),
        ("How can I reset my password?", "provide_password_reset_instructions", "Low", "Neutral", False, False, "You can use the Forgot Password option on the login page.", False),
        ("I want to change my registered email.", "provide_account_instructions", "Low", "Neutral", False, False, "I can guide you through updating your account information.", False),
        ("My account has been locked.", "escalate_account_access", "High", "Negative", False, True, "I'll refer your account access issue to our support team.", False),
        ("How do I update my phone number?", "provide_account_instructions", "Low", "Neutral", False, False, "You can update your phone number through account settings.", False),
    ],

    "Other": [
        ("Do you offer gift wrapping?", "provide_general_information", "Low", "Neutral", False, False, "I'd be happy to explain our available services.", False),
        ("What are your business hours?", "provide_general_information", "Low", "Neutral", False, False, "I'd be happy to help you find our business hours.", False),
        ("Do you sell gift cards?", "provide_general_information", "Low", "Neutral", False, False, "I can provide information about our gift cards.", False),
        ("How can I contact customer support?", "provide_contact_information", "Low", "Neutral", False, False, "I can help you find our customer support contact information.", False),
        ("Thank you for your excellent service!", "acknowledge_feedback", "Low", "Positive", False, False, "Thank you for your kind feedback!", False),
    ]
}


# Different natural-language formulations.
VARIATIONS = [
    "{}",
    "Hello, {}",
    "Hi, {}",
    "Could you please help me? {}",
    "I need some assistance. {}",
    "{} Please help me.",
    "{} Can you look into this?",
    "I have a question. {}",
    "I'm contacting support because {}",
    "{} I would appreciate your help.",
    "Good day! {}",
    "Can someone assist me? {}",
    "{} Please let me know what I should do.",
    "I would like to ask about this: {}",
    "{} Could you check this for me?",
    "I'm having an issue. {}",
    "{} I need your assistance.",
    "Can you help me with this? {}",
    "{} Thank you for looking into this.",
    "I wanted to report that {}",
    "{} What are the next steps?",
    "Please advise me. {}",
    "I need help regarding this issue: {}",
    "{} I'd appreciate a quick response.",
    "Support team, {}",
]


def generate_examples():

    examples = []
    used_messages = set()

    for category, scenarios in SCENARIOS.items():

        for scenario_index, scenario in enumerate(scenarios):

            (
                message,
                action,
                priority,
                sentiment,
                tool_required,
                escalation,
                response,
                needs_order
            ) = scenario

            for variation_index, template in enumerate(VARIATIONS):

                customer_message = template.format(message)

                if customer_message in used_messages:
                    continue

                used_messages.add(customer_message)

                # These IDs are synthetic and MUST NOT be
                # used for real PostgreSQL order lookups.
                order_id = (
                    f"SYN-{category[:3].upper()}-{scenario_index:02d}-{variation_index:02d}"
                    if needs_order else None
                )

                examples.append({
                    "scenario_id": f"{category}_{scenario_index}",
                    "customer_message": customer_message,
                    "order_id": order_id,
                    "category": category,
                    "priority": priority,
                    "sentiment": sentiment,
                    "recommended_action": action,
                    "tool_required": tool_required,
                    "escalation": escalation,
                    "ideal_response": response
                })

    random.shuffle(examples)

    return examples


def main():

    examples = generate_examples()

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)

    with open(OUTPUT, "w", encoding="utf-8") as file:
        for example in examples:
            file.write(
                json.dumps(example, ensure_ascii=False) + "\n"
            )

    print("\n========== DATASET GENERATED ==========")
    print("Total examples:", len(examples))
    print("Unique messages:", len({
        x["customer_message"] for x in examples
    }))

    for category in SCENARIOS:
        count = sum(
            x["category"] == category for x in examples
        )
        print(category, ":", count)

    print("\nSaved to:", OUTPUT)


if __name__ == "__main__":
    main()


