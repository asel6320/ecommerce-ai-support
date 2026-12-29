"""Verified Colab architecture: FastAPI ASGI routes and Telegram in one process.
No localhost server, tunnel or public port. The real model and PostgreSQL are used.
"""
import os
import json
from fastapi.testclient import TestClient
from app.database.connection import engine
from sqlalchemy import text
from app.main import app
from app.telegram_bot import TelegramBot


def main():
    # Check PostgreSQL before allocating GPU memory.
    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))
    print("PostgreSQL ready.", flush=True)
    with TestClient(app) as client:
        print("FastAPI ready; trained model loaded.", flush=True)
        if not os.environ.get("TELEGRAM_BOT_TOKEN"):
            from scripts.demo_requests import CASES
            headers = {"X-API-Key": os.environ["SUPPORT_API_KEY"]}
            print("No Telegram token: running two genuine API demo requests.")
            for name, order, user_id, message in CASES[:2]:
                response = client.post("/support/analyze", headers=headers, json={
                    "order_id": order, "telegram_user_id": user_id, "customer_message": message})
                response.raise_for_status()
                result = response.json()
                print(name, "\nCustomer:", message, "\nAI:", result["reply"],
                      "\nInternal analysis:", json.dumps(result["analysis"], ensure_ascii=False), flush=True)
            return
        bot = TelegramBot()
        bot.backend.close()

        def api_call(method, path, **kwargs):
            response = client.request(method, path, headers=bot.api_headers, **kwargs)
            print(method, path, response.status_code, flush=True)
            response.raise_for_status()
            return response.json()

        bot.api_call = api_call
        bot.run()


if __name__ == "__main__":
    main()
