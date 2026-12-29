"""Create local-only secrets. Standard library only; no external API calls."""
from pathlib import Path
from urllib.parse import urlparse
import getpass
import re
import secrets

ROOT = Path(__file__).resolve().parents[1]
env = ROOT / ".env"
if env.exists():
    raise SystemExit(".env already exists; edit it deliberately instead of overwriting secrets.")

def repository_id(value):
    value = value.strip().removesuffix("/")
    if value.startswith("https://huggingface.co/"):
        value = urlparse(value).path.strip("/")
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", value) or "YOUR_HF_USERNAME" in value:
        raise SystemExit("Enter the actual owner/repository ID, or the root model URL.")
    return value

default = next((line.partition("=")[2] for line in (ROOT/".env.example").read_text().splitlines()
                if line.startswith("ADAPTER_ID=")), "")
if "YOUR_HF_USERNAME" in default:
    default = ""
answer = input(f"Hugging Face adapter repository{f' [{default}]' if default else ''}: ").strip()
adapter = repository_id(answer or default)
owner = adapter.split("/")[0]
hf_token = getpass.getpass("Your own Hugging Face read token (Enter if public): ").strip()
telegram_token = getpass.getpass("Your own Telegram bot token (Enter to skip Telegram): ").strip()
for name, value in (("HF_TOKEN", hf_token), ("TELEGRAM_BOT_TOKEN", telegram_token)):
    if value and not re.fullmatch(r"[A-Za-z0-9_:\-]+", value):
        raise SystemExit(f"Invalid {name} format.")
values = {
    "ADAPTER_ID": adapter, "DATASET_ID": f"{owner}/ecommerce-customer-support",
    "HF_TOKEN": hf_token, "TELEGRAM_BOT_TOKEN": telegram_token,
    "POSTGRES_PASSWORD": secrets.token_hex(24),
    "SUPPORT_API_KEY": secrets.token_urlsafe(32),
    "DEMO_ENROLL_CODE": secrets.token_urlsafe(12),
    "DEMO_OPERATOR_CODE": secrets.token_urlsafe(12),
    "CPU_THREADS": "4", "API_PORT": "8080",
}
# Exclusive creation, no accidental replacement.
with env.open("x", encoding="utf-8") as f:
    f.writelines(f"{name}={value}\n" for name, value in values.items())
try:
    env.chmod(0o600)
except OSError:
    pass
print("Created local .env. No secrets printed. Do not commit or share it.")
