"""Local integration test with actual ORM and fake Qwen; no downloads or Telegram API calls.
Run: python -m tests.test_demo_backend
Uses a disposable SQLite file, never the student's PostgreSQL database.
"""
import os
import tempfile
from pathlib import Path

test_dir = tempfile.TemporaryDirectory()
os.environ["DATABASE_URL"] = "sqlite:///" + str(Path(test_dir.name) / "test.db")
os.environ["SUPPORT_API_KEY"] = "test-only-key"
os.environ["DEMO_ENROLL_CODE"] = "test-only-code"

from fastapi.testclient import TestClient
from sqlalchemy import select
from app.database.connection import Base, engine, SessionLocal
from app.database.models import Order, SupportTicket, ToolCallLog, TicketMessage
from app.database.seed import seed_database
from app.database.seed_demo import seed_demo
from app.services.ai_model import Classification
from app.main import create_app

USER = 9876543210  # exercises BIGINT/64 bit Telegram identity
HEADERS = {"X-API-Key": "test-only-key"}


class FakeModel:
    def __init__(self):
        self.first = 0
        self.second = 0
        self.bad_selection = False
        self.bad_classification = False

    def classify(self, message, order_id=None):
        self.first += 1
        if self.bad_classification:
            raise ValueError("synthetic error")
        text = message.lower()
        category = ("Refund" if "refund" in text else "Cancellation" if "cancel" in text
                    else "Payment" if "charge" in text else "Account" if "password" in text
                    else "Delivery" if "order" in text or "arrived" in text else "Other")
        return Classification(category=category, priority="Medium", sentiment="Neutral",
                              recommended_action="check_status", tool_required=False,
                              escalation=False, ideal_response="Unsafe candidate must not be printed.")

    def select_reply(self, message, facts, decision, candidates):
        self.second += 1
        return 99 if self.bad_selection else 1


def run():
    Base.metadata.create_all(engine)
    seed_database()
    seed_demo()
    fake = FakeModel()

    with TestClient(create_app(fake)) as client:
        assert client.get("/demo/orders", params={"telegram_user_id": USER}).status_code == 401
        assert client.post("/demo/enroll", headers=HEADERS, json={"code": "bad", "telegram_user_id": USER}).status_code == 403
        assert client.post("/demo/enroll", headers=HEADERS, json={
            "code": "test-only-code", "telegram_user_id": USER}).status_code == 200
        assert len(client.get("/demo/orders", headers=HEADERS,
                              params={"telegram_user_id": USER}).json()["orders"]) == 7
        assert client.get("/demo/orders", headers=HEADERS,
                          params={"telegram_user_id": 900000001}).status_code == 403

        cases = [
            ("Delayed delivery", "Where is my order #20001?", None, True, True, False, "In Transit"),
            ("Delivered dispute", "Order 20002 says delivered, but I never received it.", None, True, True, True, "operator queue"),
            ("Cancellation review", "I want to cancel order 20003.", None, True, True, False, "Cancellation has not been performed"),
            ("Completed refund", "Where is my refund for order 20004?", None, True, True, False, "Completed"),
            ("Dispatched cancellation", "Please cancel order 20005.", None, True, True, True, "operator queue"),
            ("Payment dispute", "I was charged twice.", None, False, False, True, "operator queue"),
            ("Missing reference", "Where is my order?", None, False, False, False, "order number"),
            ("Cross-account lookup denied", "Where is order 10001?", None, True, False, False, "couldn't"),
            ("Unknown order", "Where is order 29999?", None, True, False, False, "couldn't"),
            ("Account question", "How can I reset my password?", None, False, False, False, "Forgot Password"),
            ("Multiple references", "Where are orders 20001 and 20002?", None, False, False, False, "one five-digit"),
            ("Follow-up order", "Where is my order?", "20007", True, True, False, "20007"),
        ]
        escalation_id = None
        for name, text, ref, called, found, escalation, expect in cases:
            before = fake.second
            r = client.post("/support/analyze", headers=HEADERS, json={
                "telegram_user_id": USER, "order_id": ref, "customer_message": text})
            assert r.status_code == 200, (name, r.text)
            data = r.json()
            assert data["order_lookup"] == {"called": called, "found": found}, (name, data)
            assert data["escalation"] == escalation, (name, data)
            assert data["second_model_request"] == called
            assert fake.second - before == int(called), name
            assert expect.lower() in data["reply"].lower(), (name, data["reply"])
            assert "Unsafe candidate" not in data["reply"]
            if name == "Delivered dispute":
                escalation_id = data["ticket_id"]
            print("PASS:", name)

        fake.bad_selection = True
        data = client.post("/support/analyze", headers=HEADERS, json={
            "telegram_user_id": USER, "customer_message": "Where is my order 20001?"
        }).json()
        assert data["second_model_fallback"] and "20001" in data["reply"]
        fake.bad_selection = False
        print("PASS: Invalid second-stage output -> safe fallback")

        fake.bad_classification = True
        data = client.post("/support/analyze", headers=HEADERS, json={
            "telegram_user_id": USER, "customer_message": "Help me please"
        }).json()
        assert data["model_fallback"] and data["escalation"]
        fake.bad_classification = False
        print("PASS: Invalid first-stage output -> operator queue")

        queue = client.get("/operator/tickets", headers=HEADERS).json()["tickets"]
        assert any(t["ticket_id"] == escalation_id for t in queue)
        assert client.get(f"/operator/tickets/{escalation_id}/target", headers=HEADERS).json()["telegram_user_id"] == USER
        assert client.post(f"/operator/tickets/{escalation_id}/reply", headers=HEADERS,
                           json={"text": "I will investigate the missing parcel."}).status_code == 200
        assert all(t["ticket_id"] != escalation_id for t in client.get("/operator/tickets", headers=HEADERS).json()["tickets"])
        # Note: the test records an operator reply, but never calls Telegram.
        with SessionLocal() as db:
            assert db.get(Order, "20003").status == "Processing"
            assert db.get(SupportTicket, escalation_id).ticket_status == "Operator Responded"
            assert db.scalar(select(TicketMessage).where(TicketMessage.ticket_id == escalation_id,
                             TicketMessage.sender_type == "Operator"))
            assert db.scalar(select(ToolCallLog).where(ToolCallLog.ticket_id == escalation_id,
                             ToolCallLog.success.is_(True)))
            assert db.scalar(select(ToolCallLog).where(ToolCallLog.order_id == "10001",
                             ToolCallLog.success.is_(False)))
        print("PASS: Operator queue, persisted messages, tool logs, no order mutation")
        print("All integration assertions passed (fake model, disposable SQLite database).")


if __name__ == "__main__":
    try:
        run()
    finally:
        engine.dispose()
        test_dir.cleanup()
