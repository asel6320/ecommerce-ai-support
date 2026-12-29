"""Send real requests to the Docker API; no Telegram token required."""
import argparse
import json
import os
import httpx

CASES = [
    ("Delayed delivery", "10004", 900000004, "Where is my order 10004? It hasn't arrived."),
    ("Delivered dispute", "10005", 900000005, "Order 10005 says delivered, but I never received it."),
    ("Cancellation review", "10002", 900000002, "I want to cancel order 10002."),
    ("Refund completed", "10006", 900000006, "Where is my refund for order 10006?"),
    ("Payment dispute", "10016", 900000006, "I was charged twice for order 10016."),
    ("Cross-account lookup", "10001", 900000002, "Where is my order 10001?"),
    ("Account question", None, 900000001, "How can I reset my password?"),
]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--all", action="store_true", help="Run all seven cases (slow on CPU)")
    args = parser.parse_args()
    address = os.environ.get("SUPPORT_API_URL", "http://127.0.0.1:8000")
    with httpx.Client(base_url=address, timeout=600, trust_env=False,
                      headers={"X-API-Key": os.environ["SUPPORT_API_KEY"]}) as client:
        health = client.get("/health")
        health.raise_for_status()
        print("Model:", health.json(), flush=True)
        for name, order, customer, message in (CASES if args.all else CASES[:1]):
            response = client.post("/support/analyze", json={
                "order_id": order, "telegram_user_id": customer, "customer_message": message,
            })
            response.raise_for_status()
            result = response.json()
            print(f"\n{name}: {message}", flush=True)
            print("Customer sees:", result["reply"], flush=True)
            print("Internal analysis:", json.dumps(result.get("analysis"), ensure_ascii=False), flush=True)
            print("Order lookup:", result.get("order_lookup"),
                  "| second model request:", result.get("second_model_request"),
                  "| escalation:", result.get("escalation"), flush=True)
        queue = client.get("/operator/tickets")
        queue.raise_for_status()
        print("\nOpen operator tickets:", len(queue.json()["tickets"]), flush=True)
    print("\nFinished. These are live demo responses, not model-evaluation scores.")


if __name__ == "__main__":
    main()
