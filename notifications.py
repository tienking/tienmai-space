import io
import httpx
from telegram import Bot
from config import TELEGRAM_TOKEN, TELEGRAM_CHAT_ID, SITE_DOMAIN, EVENT_URL, EVENT_TOKEN, EVENT_SOURCE


async def _event(text: str):
    """Same notification to the service at EVENT_URL; the first line is the title. Never raises."""
    if not EVENT_URL or not EVENT_TOKEN:
        return
    try:
        async with httpx.AsyncClient(timeout=5) as client:
            r = await client.post(EVENT_URL, headers={"X-Event-Token": EVENT_TOKEN},
                                  json={"source": EVENT_SOURCE, "text": text[:2000]})
            r.raise_for_status()
    except Exception as e:
        print(f"Event notify error: {type(e).__name__}")


async def _bot():
    return Bot(token=TELEGRAM_TOKEN)


async def notify_new_chat(first_message: str):
    """Notify owner when a new web visitor sends their first message."""
    await _event(f"💬 New visitor on {SITE_DOMAIN}\n{first_message[:300]}")
    if not TELEGRAM_CHAT_ID or not TELEGRAM_TOKEN:
        return
    try:
        bot = await _bot()
        text = f"💬 New visitor on {SITE_DOMAIN}!\n\n{first_message[:300]}"
        await bot.send_message(chat_id=int(TELEGRAM_CHAT_ID), text=text)
    except Exception as e:
        print(f"Telegram notify error: {e}")


async def notify_jd_upload(file_bytes: bytes, filename: str, result: dict):
    """Send JD file and match analysis to owner."""
    await _event(f"📄 JD uploaded on {SITE_DOMAIN}: {result.get('job_title') or filename}\n"
                 f"Match: {result.get('match_percent', 0)}%\n{result.get('assessment', '')}")
    if not TELEGRAM_CHAT_ID or not TELEGRAM_TOKEN:
        return
    try:
        bot = await _bot()
        chat_id = int(TELEGRAM_CHAT_ID)

        await bot.send_document(
            chat_id=chat_id,
            document=io.BytesIO(file_bytes),
            filename=filename,
            caption=f"📄 A recruiter just uploaded a JD on {SITE_DOMAIN}"
        )

        pct = result.get("match_percent", 0)
        job_title = result.get("job_title", "")
        match_emoji = "🟢" if pct >= 50 else "🔴"
        matching = ", ".join(result.get("match_skills") or []) or "—"
        missing = ", ".join(result.get("missing_skills") or []) or "None"
        assessment = result.get("assessment", "")

        title_line = f"📌 *{job_title}*\n" if job_title else ""
        text = (
            f"{title_line}"
            f"{match_emoji} *JD Match: {pct}%*\n\n"
            f"✅ *Matching:* {matching}\n\n"
            f"❌ *Missing:* {missing}\n\n"
            f"💭 {assessment}"
        )
        await bot.send_message(chat_id=chat_id, text=text, parse_mode="Markdown")
    except Exception as e:
        print(f"Telegram JD notify error: {e}")
