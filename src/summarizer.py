"""
summarizer.py — Gemini → Groq → Fallback (O'zbek summaries)
"""

import os
import json

try:
    import google.generativeai as genai
    HAS_GEMINI = True
except ImportError:
    HAS_GEMINI = False

try:
    from groq import Groq
    HAS_GROQ = True
except ImportError:
    HAS_GROQ = False


async def summarize_posts(posts: list[dict]) -> list[dict]:
    """Har bir postga O'zbek qisqacha qos'ish (Gemini → Groq → Text)."""
    
    if not posts:
        return posts

    # TRY 1: GEMINI
    if HAS_GEMINI:
        api_key = os.environ.get("GEMINI_API_KEY")
        if api_key:
            genai.configure(api_key=api_key)
            model = genai.GenerativeModel("gemini-2.0-flash")
            
            for post in posts:
                text = post.get("text", "")[:500]
                if not text:
                    post["summary"] = ""
                    continue

                prompt = f"""
Telegram post'i (Ingliz tilida):

{text}

Shu post haqida O'zbek tilida 1-2 JUMLA QISQACHA TEKST yoz:
- emoji ❌
- markdown ❌
- FAQAT O'ZBEK TILIDA TEKSTI
- 50-100 belga

O'ZBEK QISQACHA:"""

                try:
                    response = model.generate_content(prompt, stream=False)
                    summary = response.text.strip()[:150]
                    post["summary"] = summary
                    print(f"✅ Gemini: {text[:30]}... → {summary[:40]}...")
                    continue  # Success, next post
                except Exception as e:
                    print(f"⚠️  Gemini error: {str(e)[:50]}... → Groq fallback")
                    # Fall through to Groq
                    break  # Exit Gemini loop, try Groq for all

            # If all posts got Gemini summaries, return early
            if all("summary" in p for p in posts):
                return posts

    # TRY 2: GROQ (fallback)
    if HAS_GROQ:
        groq_key = os.environ.get("GROQ_API_KEY")
        if groq_key:
            client = Groq(api_key=groq_key)
            
            for post in posts:
                if "summary" in post and post["summary"]:
                    continue  # Already has summary from Gemini
                
                text = post.get("text", "")[:500]
                if not text:
                    post["summary"] = ""
                    continue

                prompt = f"""
Ingliz teksti → O'zbek 1-2 gapda qayta yoz (sodda, umumiy):

{text}

QAYDALAR:
- Faqat O'zbek teksti
- Emoji, markdown yo'q
- 50-100 belga
- Sodda, umumiy

O'ZBEK TEXTI:"""

                try:
                    message = client.chat.completions.create(
                        model="llama-3.3-70b-versatile",
                        messages=[{"role": "user", "content": prompt}],
                        temperature=0.3,
                        max_tokens=100,
                    )
                    summary = message.choices[0].message.content.strip()[:150]
                    post["summary"] = summary
                    print(f"✅ Groq: {text[:30]}... → {summary[:40]}...")
                except Exception as e:
                    print(f"⚠️  Groq error: {e}, text fallback")
                    # Fall through to text fallback
                    post["summary"] = text[:100].rstrip() + ("..." if len(text) > 100 else "")

            return posts

    # TRY 3: FALLBACK (raw text)
    print("⚠️  Gemini/Groq unavailable, using text[:100] fallback")
    for p in posts:
        text = p.get("text", "")[:100]
        p["summary"] = text.rstrip() + ("..." if len(p.get("text", "")) > 100 else "")

    return posts
