"""
main.py — Asosiy orchestrator.
GitHub Actions digest workflow tomonidan chaqiriladi.

Flow: channels.json → reader → filter → poster
"""

import asyncio
import os
import sys

# src/ papkasini path'ga qo'shamiz
sys.path.insert(0, os.path.dirname(__file__))

from dotenv import load_dotenv

load_dotenv()  # Local test uchun (.env) — GitHub Actions'da Secrets ishlatiladi

from src.reader import read_all_channels, load_channels
from src.filter import filter_and_summarize
from src.poster import post_digest


async def main():
    print("=" * 50)
    print("🚀 Telegram News Agent — Digest Run")
    print("=" * 50 + "\n")

    # 1. Kanallar ro'yxatini yukla
    try:
        channels = load_channels("channels.json")
    except FileNotFoundError:
        print("❌ channels.json topilmadi!")
        sys.exit(1)

    if not channels:
        print("⚠️  Kanallar ro'yxati bo'sh. channels.json ga kanal qo'shing.")
        sys.exit(0)

    print(f"📋 {len(channels)} ta kanal topildi: {', '.join(channels[:5])}{'...' if len(channels) > 5 else ''}\n")

    # 2. Postlarni o'qi
    raw_posts = await read_all_channels(channels)

    if not raw_posts:
        print("⚠️  Hech qanday yangi post topilmadi.")
        await post_digest([])  # SEND_EMPTY_DIGEST = true bo'lsa yuboradi
        return

    # 3. Filter va summarize
    selected = filter_and_summarize(raw_posts)

    # 4. Kanalga yuborish
    await post_digest(selected)

    print("\n" + "=" * 50)
    print(f"✅ Digest tugadi. {len(selected)} ta yangilik yuborildi.")
    print("=" * 50)


if __name__ == "__main__":
    asyncio.run(main())
