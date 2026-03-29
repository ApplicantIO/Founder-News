"""
filter.py — Groq bilan relevance score + hashtag detection.
"""

import json
import os
import re
from groq import Groq


def filter_posts(posts: list[dict]) -> list[dict]:
    """Groq bilan postlarni relevance + hashtag qiladi."""
    if not posts:
        return []

    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        print("❌ GROQ_API_KEY topilmadi!")
        # Return all posts anyway with defaults
        for p in posts:
            p["score"] = 5
            p["hashtags"] = ["#news"]
        return posts

    client = Groq(api_key=api_key)
    
    # Short summaries for efficiency
    posts_text = "\n".join([f"[{i}] @{p['channel'].lstrip('@')}: {p['text'][:100]}" for i, p in enumerate(posts)])

    prompt = f"""Tahlil qil: Founder, startup, AI, investment relevantmi?

{posts_text}

JSON natija (HECHNARSA emas, FAQAT JSON):
{{"results": [{{"index": 0, "relevant": true, "score": 8, "hashtags": ["#startup"]}}]}}"""

    try:
        message = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.2,
            max_tokens=512,
        )

        raw = message.choices[0].message.content.strip()
        
        # Clean JSON
        if not raw:
            raise ValueError("Empty response from Groq")
        
        # Try removing markdown code blocks
        if "```" in raw:
            parts = raw.split("```")
            raw = parts[1] if len(parts) > 1 else raw
            if raw.startswith("json"):
                raw = raw[4:]
        
        raw = raw.strip()
        
        # Extract JSON if wrapped in text
        json_match = re.search(r'\{.*\}', raw, re.DOTALL)
        if json_match:
            raw = json_match.group(0)

        data = json.loads(raw)
        results = data.get("results", [])

        filtered = []
        for result in results:
            idx = result.get("index")
            if isinstance(idx, int) and 0 <= idx < len(posts) and result.get("relevant"):
                post = posts[idx].copy()
                post["score"] = result.get("score", 5)
                hashtags = result.get("hashtags", [])
                # Ensure hashtags are strings
                post["hashtags"] = [str(h) for h in (hashtags if isinstance(hashtags, list) else [])]
                filtered.append(post)

        print(f"✅ Filter: {len(posts)} → {len(filtered)} relevant")
        return filtered

    except json.JSONDecodeError as e:
        print(f"⚠️  Filter JSON error: {e}")
        # Fallback: return all posts as relevant
        for p in posts:
            p["score"] = 5
            p["hashtags"] = ["#news"]
        return posts
    
    except Exception as e:
        print(f"⚠️  Filter error: {e}")
        # Return all posts as fallback
        for p in posts:
            p["score"] = 5
            p["hashtags"] = ["#news"]
        return posts
