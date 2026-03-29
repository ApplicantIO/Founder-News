"""
filter.py — Groq bilan relevance score + hashtag detection.
V2 architecture: minimal filtering before summarizer.
"""

import json
import os
from groq import Groq


def filter_posts(posts: list[dict]) -> list[dict]:
    """Groq bilan postlarni relevance + hashtag qiladi."""
    if not posts:
        return []

    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        print("❌ GROQ_API_KEY topilmadi!")
        # Return all posts anyway
        for p in posts:
            p["score"] = 5
            p["hashtags"] = ["#news"]
        return posts

    client = Groq(api_key=api_key)
    posts_text = "\n".join([f"[{i}] {p['channel']}: {p['text'][:150]}" for i, p in enumerate(posts)])

    prompt = f"""
Quyidagi Telegram post'larini tahlil qil. Founder, startup, AI, investment haqidami?

{posts_text}

NATIJA (FAQAT JSON, HECH QA'P MARKDOWN):
{{
  "results": [
    {{"index": 0, "relevant": true, "score": 8, "hashtags": ["#startup", "#funding"]}}
  ]
}}

relevant: true/false
score: 1-10
hashtags: 1-3 ta (#startup #funding #ai #product #market #legal #team)
"""

    try:
        message = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.2,
            max_tokens=1024,
        )

        raw = message.choices[0].message.content.strip()
        if raw.startswith("```"):
            raw = raw.split("```")[1].strip()
            if raw.startswith("json"):
                raw = raw[4:].strip()

        data = json.loads(raw)
        results = data.get("results", [])

        filtered = []
        for result in results:
            idx = result.get("index")
            if 0 <= idx < len(posts) and result.get("relevant"):
                post = posts[idx].copy()
                post["score"] = result.get("score", 5)
                post["hashtags"] = result.get("hashtags", [])
                filtered.append(post)

        print(f"✅ Filter: {len(posts)} postdan {len(filtered)} ta relevant")
        return filtered

    except Exception as e:
        print(f"⚠️  Filter xatoligi: {e}, barchasini relevant deb qaytarish...")
        for p in posts:
            p["score"] = 5
            p["hashtags"] = ["#news"]
        return posts
