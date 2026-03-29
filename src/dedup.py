"""
dedup.py — O'xshash yangiliklar grouplab birlashtirish.
"""

import json
from groq import Groq
import os


def dedup_posts(posts: list[dict]) -> list[dict]:
    """O'xshash postlarni bir title + many sources qilish."""
    if len(posts) <= 1:
        return posts

    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        print("⚠️  GROQ_API_KEY yo'q, dedup qilmay qaytarish...")
        return posts

    client = Groq(api_key=api_key)
    
    # Har bir post uchun birinchi 100 char'ni "title" sifatida ishlatamiz
    posts_summary = [f"[{i}] {p.get('text', '')[:100]}" for i, p in enumerate(posts)]
    posts_text = "\n".join(posts_summary)

    prompt = f"""
Quyidagi post'larni gurupala. O'xshash MAVZULI yoki QILOQ SHUNING UCHUN bir gruppa:

{posts_text}

Natija (FAQAT JSON, HECH QA'P MARKDOWN):
{{
  "groups": [
    {{"index": 0, "group_id": "A"}},
    {{"index": 1, "group_id": "A"}},
    {{"index": 2, "group_id": "B"}}
  ]
}}

QOIDALAR:
- Har bir post uchun "index" va "group_id" berish
- O'xshash = bir group_id
- group_id: A, B, C, D, ... (harflar)
"""

    try:
        message = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.2,
            max_tokens=512,
        )

        raw = message.choices[0].message.content.strip()
        if raw.startswith("```"):
            raw = raw.split("```")[1].strip()
            if raw.startswith("json"):
                raw = raw[4:].strip()

        data = json.loads(raw)
        groups_data = data.get("groups", [])

        # Gruprash index bo'yicha
        grouped = {}
        for item in groups_data:
            idx = item.get("index")
            gid = item.get("group_id")
            if 0 <= idx < len(posts) and gid:
                if gid not in grouped:
                    grouped[gid] = []
                grouped[gid].append(posts[idx])

        # Har bir group uchun merged post qilsh
        deduped = []
        for gid, group_posts in sorted(grouped.items()):
            if not group_posts:
                continue
            
            # Birinchi post'ni base sifatida olamiz
            merged = group_posts[0].copy()
            
            # Barcha sources'ni birlashtiramiz
            all_sources = []
            for p in group_posts:
                all_sources.append({
                    "channel": p.get("channel"),
                    "link": p.get("link")
                })

            # Duplicate sources'ni olib tashlamiz (channel bo'yicha)
            seen_channels = set()
            unique_sources = []
            for src in all_sources:
                if src["channel"] not in seen_channels:
                    unique_sources.append(src)
                    seen_channels.add(src["channel"])

            merged["sources"] = unique_sources
            deduped.append(merged)

        print(f"✅ Dedup: {len(posts)} → {len(deduped)} unique")
        return deduped

    except Exception as e:
        print(f"⚠️  Dedup xatoligi: {e}")
        # Fallback: har bir post'ni alohida source sifatida qaytarish
        for p in posts:
            p["sources"] = [{"channel": p.get("channel"), "link": p.get("link")}]
        return posts
