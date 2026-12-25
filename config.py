import os
from dotenv import load_dotenv

# ENV_FILE points a second site (same code, its own data) at its own .env. Without it the
# .env next to the code is used, which would leak this site's secrets into the other one.
load_dotenv(os.getenv("ENV_FILE") or None)

# --- Secrets (stored in .env, never commit) ---
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")
# Optional: post the same owner notifications as JSON {source, text} to another service. Empty = off.
EVENT_URL = os.getenv("EVENT_URL") or ""
EVENT_TOKEN = os.getenv("EVENT_TOKEN") or ""
EVENT_SOURCE = os.getenv("EVENT_SOURCE") or "portfolio"
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

# Optional relay for Gemini calls (Cloudflare Worker "gemini-relay"): Google refuses the VPS IP
# ("User location is not supported"). Empty GEMINI_BASE_URL = call Google directly.
GEMINI_BASE_URL = os.getenv("GEMINI_BASE_URL") or ""
GEMINI_RELAY_TOKEN = os.getenv("GEMINI_RELAY_TOKEN") or ""
GEMINI_HTTP_OPTIONS = ({"base_url": GEMINI_BASE_URL, "headers": {"x-relay-token": GEMINI_RELAY_TOKEN}}
                       if GEMINI_BASE_URL else None)
MONGODB_URL = os.getenv("MONGODB_URL")
JWT_SECRET = os.getenv("JWT_SECRET")
# First admin account, created on startup only while the database has none.
ADMIN_USERNAME = os.getenv("ADMIN_USERNAME")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD")

# --- Site identity: one codebase serves several domains, each with its own database ---
SITE_DOMAIN = os.getenv("SITE_DOMAIN") or "tienmai.space"
DB_NAME = os.getenv("DB_NAME") or "tienmai"
# Files the admin uploads (resume) live here, outside the code checkout.
DATA_DIR = os.getenv("DATA_DIR") or "/root/tienmai-bot"

# --- App config (edit here, safe to commit) ---
WEBHOOK_URL = f"https://{SITE_DOMAIN}/webhook"
