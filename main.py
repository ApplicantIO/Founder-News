"""
main.py — V2 Orchestrator (daily message bilan state management)

Pipeline:
1. State load (today's message_id?)
2. Reader: 50+ kanal → raw posts
3. Filter: Groq relevance + hashtags
4. Dedup: Groq similarity grouping
5. Summarizer: Gemini O'zbek qisqacha
6. Formatter: Markdown dzen style
7. Poster: send new yoki edit existing
8. State save (new message_id)
"""

import asyncio
import os
import sys
import json
from datetime import datetime

sys.path.insert(0, os.path.dirname(__file__))

from dotenv import load_dotenv
load_dotenv()

from src.reader import read_all_channels, load_channels
from src.filter import filter_posts
from src.dedup import dedup_posts
from src.summarizer import summarize_posts
from src.formatter import format_digest
from src.poster import post_or_update
from src.state import load_state, save_state, is_new_day


async def main():
    print("=" * 60)
    print("🚀 Telegram News Agent V2 — Daily Digest")
    print("=" * 60 + "\n")

    # 1️⃣ State load
    state = await load_state()
    is_new = await is_new_day(state)
    print(f"📊 State: {state}")
    print(f"{'🆕 NEW DAY' if is_new else '📝 EDIT TODAY'}\n")

    # 2️⃣ Kanallarni load
    try:
        channels = load_channels("channels.json")
    except FileNotFoundError:
        print("❌ channels.json topilmadi!")
        sys.exit(1)

    if not channels:
        print("⚠️  Kanallar bo'sh")
        return

    print(f"📋 {len(channels)} ta kanal\n")

    # 3️⃣ Reader: postlarni o'qi
    raw_posts = await read_all_channels(channels)
    if not raw_posts:
        print("⚠️  Yangilik topilmadi")
        return

    print(f"📥 Raw posts: {len(raw_posts)}\n")

    # 4️⃣ Filter: Groq relevance
    filtered = filter_posts(raw_posts)
    print(f"✅ Filtered: {len(filtered)}\n")

    # 5️⃣ Dedup: similarity grouping
    deduped = dedup_posts(filtered)
    print(f"🔗 Deduplicated: {len(deduped)}\n")

    # 6️⃣ Summarizer: O'zbek qisqacha
    summarized = await summarize_posts(deduped)
    print(f"📝 Summarized\n")

    # 7️⃣ Formatter: dzen style
    final_text = format_digest(summarized)
    if not final_text:
        print("⚠️  Format bo'sh")
        return

    print(f"📄 Formatted ({len(final_text)} chars)\n")

    # 8️⃣ Poster: send/edit dengan state
    # Yangi kun bo'lsa message_id = None (yangi message yuborish)
    msg_id = None if is_new else state.get("message_id")
    new_msg_id = await post_or_update(final_text, message_id=msg_id)

    if new_msg_id:
        # Save state dengan date diupdate ke hari ini
        today = datetime.now().strftime("%Y-%m-%d")
        new_state = {
            "date": today,
            "message_id": new_msg_id,
            "news_count": len(summarized)
        }
        await save_state(new_state)
        print(f"\n✅ State saved: {new_state}")
    else:
        print("\n❌ Post gagal")

    print("\n" + "=" * 60)
    print("✅ Pipeline tugadi")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
