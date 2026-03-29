"""
One-time script: Telethon session string yaratish uchun.
Faqat bir marta ishga tushiriladi, natija GitHub Secret'ga qo'yiladi.

Usage:
    pip install telethon
    python generate_session.py
"""

import asyncio
from telethon import TelegramClient
from telethon.sessions import StringSession


async def main():
    print("=== Telethon Session String Generator ===\n")
    api_id = int(input("API_ID: ").strip())
    api_hash = input("API_HASH: ").strip()

    async with TelegramClient(StringSession(), api_id, api_hash) as client:
        session_string = client.session.save()
        print("\n✅ SESSION STRING (GitHub Secret'ga qo'ying):")
        print("-" * 60)
        print(session_string)
        print("-" * 60)
        print("\nBu stringni TELEGRAM_SESSION deb saqlang.")


if __name__ == "__main__":
    asyncio.run(main())
