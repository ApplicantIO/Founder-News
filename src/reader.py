"""
reader.py — Public kanallardan so'nggi postlarni o'qiydi.
Telethon + StringSession (stateless, GitHub Actions uchun ideal).
"""

import asyncio
import json
import os
from datetime import datetime, timezone, timedelta
from telethon import TelegramClient
from telethon.sessions import StringSession
from telethon.errors import ChannelPrivateError, UsernameNotOccupiedError


# Sozlamalar
HOURS_BACK = int(os.getenv("HOURS_BACK", "3"))       # Necha soat orqaga
MAX_POSTS_PER_CHANNEL = int(os.getenv("MAX_POSTS_PER_CHANNEL", "10"))
MIN_TEXT_LENGTH = 50  # Juda qisqa postlarni o'tkazib yuborish


async def fetch_channel_posts(
    client: TelegramClient,
    channel: str,
    since: datetime,
) -> list[dict]:
    """Bitta kanaldan postlarni o'qiydi."""
    posts = []
    try:
        async for message in client.iter_messages(
            channel,
            limit=MAX_POSTS_PER_CHANNEL,
            offset_date=datetime.now(timezone.utc),
        ):
            # Vaqt filtri
            if message.date < since:
                break

            # Faqat matnli postlar (caption yo'q bo'lsa error chiqmaydi)
            text = getattr(message, 'text', '') or getattr(message, 'caption', '') or ""
            if len(text.strip()) < MIN_TEXT_LENGTH:
                continue

            # t.me link yasash
            channel_clean = channel.lstrip("@")
            link = f"https://t.me/{channel_clean}/{message.id}"

            posts.append({
                "channel": channel,
                "message_id": message.id,
                "text": text.strip(),
                "date": message.date.isoformat(),
                "link": link,
            })

    except ChannelPrivateError:
        print(f"⚠️  {channel}: private kanal, o'tkazib yuborildi")
    except UsernameNotOccupiedError:
        print(f"⚠️  {channel}: topilmadi, o'tkazib yuborildi")
    except Exception as e:
        print(f"⚠️  {channel}: xatolik — {e}")

    return posts


async def read_all_channels(channels: list[str]) -> list[dict]:
    """Barcha kanallardan postlarni yig'adi."""
    api_id = int(os.environ["TELEGRAM_API_ID"])
    api_hash = os.environ["TELEGRAM_API_HASH"]
    session_string = os.environ["TELEGRAM_SESSION"]

    since = datetime.now(timezone.utc) - timedelta(hours=HOURS_BACK)

    all_posts = []

    async with TelegramClient(
        StringSession(session_string), api_id, api_hash
    ) as client:
        print(f"📡 {len(channels)} ta kanaldan o'qilmoqda (so'nggi {HOURS_BACK} soat)...")

        for channel in channels:
            posts = await fetch_channel_posts(client, channel, since)
            print(f"  {channel}: {len(posts)} ta post")
            all_posts.extend(posts)

    print(f"✅ Jami: {len(all_posts)} ta post topildi\n")
    return all_posts


def load_channels(filepath: str = "channels.json") -> list[str]:
    """channels.json dan ro'yxat o'qiydi."""
    with open(filepath, "r", encoding="utf-8") as f:
        data = json.load(f)
    return data.get("channels", [])


if __name__ == "__main__":
    # Test
    from dotenv import load_dotenv
    load_dotenv()
    channels = load_channels()
    posts = asyncio.run(read_all_channels(channels))
    print(json.dumps(posts[:2], ensure_ascii=False, indent=2))
