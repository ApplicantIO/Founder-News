"""
main.py — V2 Orchestrator

Pipeline:
1. State load  → bugungi message_id bormi?
2. Reader      → kanallardan postlar
3. Filter      → Groq relevance + mavzular
4. Dedup       → o'xshash yangiliklar birlashtirish
5. Summarizer  → Gemini O'zbek summary
6. Formatter   → dzen style, list[str] qaytaradi
7. Poster      → edit (bugun) yoki yangi (kun boshi)
8. State save  → message_id saqlash

Edit qoidasi:
- 00:00 da yangi message (sana bilan)
- Kun davomida → bugungi message edit + yangiliklar qo'shiladi
- 4096 dan oshsa → majburiy ikkinchi post
"""

import asyncio
import os
import sys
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

    # 1️⃣ State
    state = await load_state()
    is_new = await is_new_day(state)
    print(f"📊 State: {state}")
    print(f"{'🆕 YANGI KUN — yangi message' if is_new else '📝 BUGUN — edit qilinadi'}\n")

    # 2️⃣ Kanallar
    try:
        channels = load_channels("channels.json")
    except FileNotFoundError:
        print("❌ channels.json topilmadi!")
        sys.exit(1)

    if not channels:
        print("⚠️  Kanallar bo'sh")
        return

    print(f"📋 {len(channels)} ta kanal\n")

    # 3️⃣ Reader
    raw_posts = await read_all_channels(channels)
    if not raw_posts:
        print("⚠️  Yangilik topilmadi")
        return
    print(f"📥 Raw posts: {len(raw_posts)}\n")

    # 4️⃣ Filter
    filtered = filter_posts(raw_posts)
    print(f"✅ Filtered: {len(filtered)}\n")
    if not filtered:
        print("⚠️  Relevant yangilik topilmadi")
        return

    # 5️⃣ Dedup
    deduped = dedup_posts(filtered)
    print(f"🔗 Deduplicated: {len(deduped)}\n")

    # 6️⃣ Summarizer
    summarized = await summarize_posts(deduped)
    print(f"📝 Summarized: {len(summarized)}\n")

    # 7️⃣ Formatter → list[str]
    messages = format_digest(summarized)
    if not messages:
        print("⚠️  Format bo'sh")
        return
    print(f"📄 {len(messages)} ta message qism ({sum(len(m) for m in messages)} chars jami)\n")

    # 8️⃣ Poster
    # Yangi kun → message_id=None (yangi post)
    # Bugun    → message_id=N (edit)
    msg_id = None if is_new else state.get("message_id")
    first_msg_id = await post_or_update(messages, message_id=msg_id)

    # 9️⃣ State save
    if first_msg_id:
        today = datetime.now().strftime("%Y-%m-%d")
        new_state = {
            "date": today,
            "message_id": first_msg_id,
            "news_count": len(summarized),
        }
        await save_state(new_state)
        print(f"\n✅ State saqlandi: {new_state}")
    else:
        print("\n❌ Post yuborishda xatolik")

    print("\n" + "=" * 60)
    print("✅ Pipeline tugadi")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
