"""
poster.py — Filtrlangan postlarni Telegram kanaliga digest sifatida yuboradi.
Telegram Bot API (aiohttp orqali, hech qanday kutubxona kerak emas).
"""

import asyncio
import os
from datetime import datetime, timezone, timedelta

import aiohttp


# Toshkent timezone (+5)
TZ_OFFSET = timedelta(hours=5)

# Digest bo'sh bo'lsa ham xabar yuboriladimi?
SEND_EMPTY_DIGEST = os.getenv("SEND_EMPTY_DIGEST", "false").lower() == "true"

# Telegram API
TELEGRAM_API = "https://api.telegram.org/bot{token}/{method}"


def format_digest(selected: list[dict]) -> str | None:
    """Digest matnini formatlaydi. Bo'sh bo'lsa None qaytaradi."""
    if not selected and not SEND_EMPTY_DIGEST:
        return None

    now = datetime.now(timezone.utc) + TZ_OFFSET
    time_str = now.strftime("%d.%m.%Y | %H:%M")

    lines = [f"🗞 <b>Founder Digest</b> — {time_str}\n"]

    if not selected:
        lines.append("📭 Bu davrda founder uchun yangilik topilmadi.")
    else:
        for item in selected:
            channel = item.get("channel", "")
            summary = item.get("summary", "").strip()
            link = item.get("link", "")
            score = item.get("score", "")

            lines.append(
                f"🔹 <b>{channel}</b>\n"
                f"{summary}\n"
                f'<a href="{link}">→ Original post</a>\n'
            )

    lines.append(f"\n<i>#{len(selected)} ta yangilik | @your_channel_tag</i>")
    return "\n".join(lines)


async def send_message(token: str, chat_id: str, text: str) -> bool:
    """Telegram'ga xabar yuboradi."""
    url = TELEGRAM_API.format(token=token, method="sendMessage")

    payload = {
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "HTML",
        "disable_web_page_preview": True,
    }

    async with aiohttp.ClientSession() as session:
        async with session.post(url, json=payload) as resp:
            data = await resp.json()

            if data.get("ok"):
                print(f"✅ Digest yuborildi → {chat_id}")
                return True
            else:
                print(f"❌ Telegram xatoligi: {data.get('description')}")
                return False


async def post_digest(selected: list[dict]) -> bool:
    """To'liq digest post flow."""
    token = os.environ["TELEGRAM_BOT_TOKEN"]
    chat_id = os.environ["TARGET_CHANNEL_ID"]

    text = format_digest(selected)

    if text is None:
        print("ℹ️  Yangilik topilmadi, digest yuborilmadi")
        return False

    # Telegram 4096 belgi limitini hisobga olib split qilish
    if len(text) <= 4096:
        return await send_message(token, chat_id, text)

    # Uzun bo'lsa ikkiga bo'lib yuborish
    print("ℹ️  Digest uzun, ikki qismga bo'linmoqda...")
    mid = len(selected) // 2
    part1 = format_digest(selected[:mid]) or ""
    part2 = format_digest(selected[mid:]) or ""

    ok1 = await send_message(token, chat_id, part1 + "\n<i>(1/2)</i>")
    await asyncio.sleep(1)
    ok2 = await send_message(token, chat_id, part2 + "\n<i>(2/2)</i>")
    return ok1 and ok2


if __name__ == "__main__":
    # Test
    from dotenv import load_dotenv
    load_dotenv()

    test_selected = [
        {
            "channel": "@techcrunch",
            "link": "https://t.me/techcrunch/123",
            "summary": "OpenAI $6.6B investitsiya oldi. Sam Altman bu mablag'ni compute va research uchun ishlatishlarini aytdi.",
            "score": 9,
        }
    ]
    asyncio.run(post_digest(test_selected))
