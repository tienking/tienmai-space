from fastapi import FastAPI, Request
from telegram import Update
from telegram.ext import Application, MessageHandler, filters, ContextTypes
from google import genai
from google.genai import types
from config import TELEGRAM_TOKEN, GEMINI_API_KEY, GEMINI_HTTP_OPTIONS, WEBHOOK_URL, ADMIN_USERNAME, ADMIN_PASSWORD
from database import save_message, get_chat_history, get_ai_settings, get_admin_credentials, set_admin_credentials
from auth import hash_password
from api import router

# --- Gemini Client ---
client = genai.Client(api_key=GEMINI_API_KEY, http_options=GEMINI_HTTP_OPTIONS)

# --- Telegram & FastAPI Setup ---
app = FastAPI()
app.include_router(router)
# The Telegram bot is optional: a site without TELEGRAM_TOKEN runs without it.
bot_app = Application.builder().token(TELEGRAM_TOKEN).build() if TELEGRAM_TOKEN else None

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle incoming Telegram messages and save to MongoDB."""
    if not update.message or not update.message.text:
        return

    user_id = str(update.effective_user.id)
    user_text = update.message.text
    session_id = f"telegram_{user_id}"

    try:
        # Save user message to DB
        await save_message(session_id, "user", user_text, source="telegram")

        # Retrieve history from DB
        history = await get_chat_history(session_id, limit=20)
        contents = [
            types.Content(role=msg["role"], parts=[types.Part(text=msg["content"])])
            for msg in history
        ]

        # Call Gemini
        ai_settings = await get_ai_settings()
        model = ai_settings.get("active_model")
        response = client.models.generate_content(
            model=model,
            contents=contents
        )
        reply = response.text

        # Save model reply to DB
        await save_message(session_id, "model", reply, source="telegram")

        await update.message.reply_text(reply)

    except Exception as e:
        print(f"Telegram error: {e}")
        await update.message.reply_text("Sorry, I'm having trouble processing that right now.")

# Register message handler (excludes commands)
if bot_app:
    bot_app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

@app.on_event("startup")
async def startup():
    """Create the first admin if needed, then initialize the bot and set its webhook."""
    import os
    if ADMIN_USERNAME and ADMIN_PASSWORD and not await get_admin_credentials():
        await set_admin_credentials(ADMIN_USERNAME, hash_password(ADMIN_PASSWORD))
        print(f"Admin account created: {ADMIN_USERNAME}")
    if not bot_app:
        print("Telegram bot disabled (no TELEGRAM_TOKEN)")
        return
    await bot_app.initialize()
    if os.getenv("SKIP_WEBHOOK") == "1":
        print("Telegram webhook skipped (local dev mode)")
    else:
        await bot_app.bot.set_webhook(WEBHOOK_URL)
        print(f"Telegram bot started. Webhook set to: {WEBHOOK_URL}")

@app.on_event("shutdown")
async def shutdown():
    """Clean up on shutdown."""
    if bot_app:
        await bot_app.shutdown()

@app.post("/webhook")
async def webhook(request: Request):
    """Endpoint for Telegram to post updates via webhook."""
    if not bot_app:
        return {"ok": False}
    try:
        data = await request.json()
        update = Update.de_json(data, bot_app.bot)
        await bot_app.process_update(update)
    except Exception as e:
        print(f"Webhook processing error: {e}")
    return {"ok": True}
