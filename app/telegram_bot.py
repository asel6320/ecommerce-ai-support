"""Telegram long polling; calls the authenticated FastAPI backend on a private network."""
import hmac
import os
import re
import time
import httpx


class TelegramBot:
    def __init__(self):
        token = os.environ["TELEGRAM_BOT_TOKEN"]
        self.url = f"https://api.telegram.org/bot{token}"
        self.api = os.environ.get("SUPPORT_API_URL", "http://127.0.0.1:8000")
        self.api_headers = {"X-API-Key": os.environ["SUPPORT_API_KEY"]}
        self.operator_code = os.environ["DEMO_OPERATOR_CODE"]
        self.operator_id = None
        self.pending = {}
        self.tg = httpx.Client(timeout=40)
        self.backend = httpx.Client(timeout=float(os.environ.get("SUPPORT_REQUEST_TIMEOUT", "600")), trust_env=False)

    def telegram(self, method, **payload):
        result = self.tg.post(f"{self.url}/{method}", json=payload)
        result.raise_for_status()
        data = result.json()
        if not data.get("ok"):
            raise RuntimeError("Telegram request failed")
        return data["result"]

    def send(self, chat_id, text):
        return self.telegram("sendMessage", chat_id=chat_id, text=text[:4000])

    def api_call(self, method, path, **kwargs):
        response = self.backend.request(method, f"{self.api}{path}", headers=self.api_headers, **kwargs)
        response.raise_for_status()
        return response.json()

    def handle(self, update):
        msg = update.get("message") or {}
        chat = msg.get("chat") or {}
        sender = msg.get("from") or {}
        text = (msg.get("text") or "").strip()
        if chat.get("type") != "private" or not text or sender.get("is_bot"):
            return
        uid = sender["id"]  # Telegram-provided identity, not user-supplied
        chat_id = chat["id"]
        command, _, rest = text.partition(" ")
        command = command.split("@", 1)[0].lower()
        rest = rest.strip()

        if command == "/start":
            if not rest:
                self.send(chat_id, "Welcome! Use /start followed by the private enrollment code provided by the demo owner.")
                return
            try:
                self.api_call("POST", "/demo/enroll", json={"code": rest, "telegram_user_id": uid})
            except httpx.HTTPStatusError:
                self.send(chat_id, "Enrollment failed. Verify the private code or contact the demo owner.")
                return
            self.send(chat_id, "Welcome to customer support! Use /orders to see your demo order numbers, then type your question.")
            return

        if command == "/staff":
            if rest and hmac.compare_digest(rest, self.operator_code) and self.operator_id in (None, uid):
                self.operator_id = uid
                self.send(chat_id, "Operator mode authorized. Use /queue and /reply <ticket_id> <message>.")
            else:
                self.send(chat_id, "Operator authorization failed.")
            return

        if command == "/orders":
            try:
                data = self.api_call("GET", "/demo/orders", params={"telegram_user_id": uid})
            except httpx.HTTPStatusError:
                self.send(chat_id, "Please enroll first using /start and your private code.")
                return
            lines = [f"#{x['order_id']} — {x['product']}" for x in data["orders"]]
            self.send(chat_id, "Your orders:\n" + "\n".join(lines))
            return

        if command in ("/queue", "/reply"):
            if uid != self.operator_id:
                self.send(chat_id, "This command is for authorized operators only.")
                return
            if command == "/queue":
                result = self.api_call("GET", "/operator/tickets")
                tickets = result["tickets"]
                if not tickets:
                    self.send(chat_id, "There are no open escalations.")
                    return
                for t in tickets:
                    self.send(chat_id, f"Ticket #{t['ticket_id']} | {t['category']} | {t['priority']}\n"
                              f"Order: {t['order_id'] or 'not verified'}\n"
                              f"Message: {t['message']}\nReason: {t['reason'] or 'Review required'}")
                return
            match = re.fullmatch(r"(\d+)\s+(.{1,2000})", rest, re.S)
            if not match:
                self.send(chat_id, "Usage: /reply <ticket_id> <your response>")
                return
            ticket_id, reply = match.groups()
            try:
                target = self.api_call("GET", f"/operator/tickets/{ticket_id}/target")["telegram_user_id"]
            except httpx.HTTPStatusError:
                self.send(chat_id, "Open escalated ticket not found.")
                return
            self.send(target, "Support operator:\n" + reply)
            try:
                self.api_call("POST", f"/operator/tickets/{ticket_id}/reply", json={"text": reply})
                self.send(chat_id, f"Reply delivered for ticket #{ticket_id}.")
            except httpx.HTTPError:
                self.send(chat_id, "Reply reached the customer, but recording it failed. Do not resend automatically.")
            return

        if text.startswith("/"):
            self.send(chat_id, "Use /orders or type your customer support question.")
            return

        # Confirm that this actual Telegram sender is linked to the private demo
        # account, not merely an ID used in the original synthetic seed.
        try:
            self.api_call("GET", "/demo/orders", params={"telegram_user_id": uid})
        except httpx.HTTPStatusError:
            self.send(chat_id, "Please enroll first using /start and your private code.")
            return

        # Ask for an order ID, then keep the preceding complaint for one follow-up.
        bare_id = re.fullmatch(r"#?(\d{5})", text)
        if bare_id and uid in self.pending:
            message = self.pending[uid]
            order_id = bare_id.group(1)
        else:
            message = text
            order_id = None
            self.pending.pop(uid, None)
        self.telegram("sendChatAction", chat_id=chat_id, action="typing")
        data = self.api_call("POST", "/support/analyze", json={
            "telegram_user_id": uid, "customer_message": message[:2000], "order_id": order_id,
        })
        # IMPORTANT: the customer sees only the final reply, never internal fields.
        self.send(chat_id, data["reply"])
        if data.get("success"):
            if data.get("needs_order_id") and not data.get("escalation"):
                self.pending[uid] = message
            else:
                self.pending.pop(uid, None)
            if data.get("escalation") and self.operator_id and self.operator_id != uid:
                self.send(self.operator_id, f"New escalated ticket #{data['ticket_id']}. Use /queue.")

    def run(self):
        self.telegram("getMe")  # verify token before polling
        print("Telegram bot is ready. Open your bot and use /start with the notebook code.", flush=True)
        offset = None
        while True:
            try:
                payload = {"timeout": 20, "allowed_updates": ["message"]}
                if offset is not None:
                    payload["offset"] = offset
                updates = self.telegram("getUpdates", **payload)
                for update in updates:
                    offset = update["update_id"] + 1
                    try:
                        self.handle(update)
                    except Exception as exc:
                        # Do not log URLs (Telegram token is in the API URL) or customer content.
                        print(f"Update failed: {type(exc).__name__}", flush=True)
                        chat = update.get("message", {}).get("chat", {})
                        if chat.get("type") == "private":
                            try:
                                self.send(chat["id"], "I'm sorry, support is temporarily unavailable. Please try again.")
                            except Exception:
                                pass
            except KeyboardInterrupt:
                print("Bot stopped.")
                break
            except httpx.HTTPStatusError as exc:
                code = exc.response.status_code
                if code in (401, 404, 409):
                    print(f"Telegram polling stopped (HTTP {code}). Check token, webhook, or another running bot.", flush=True)
                    break
                print(f"Telegram HTTP {code}; retrying.", flush=True)
                time.sleep(3)
            except Exception as exc:
                print(f"Polling retry: {type(exc).__name__}", flush=True)
                time.sleep(3)


if __name__ == "__main__":
    TelegramBot().run()
