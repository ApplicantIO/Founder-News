"""
summarizer.py — Gemini bilan O'zbek tilida qisqacha 1-2 jumla
"""

import os


try:
    import google.generativeai as genai
    HAS_GEMINI = True
except ImportError:
    HAS_GEMINI = False
    print("⚠️  google-generativeai o'rnatilmagan, summarizer fallback mode")


async def summarize_posts(posts: list[dict]) -> list[dict]:
    """Har bir postga O'zbek qisqacha qos'ish."""
    if not HAS_GEMINI:
        print("⚠️  GEMINI o'rnatilmagan, text'ni qisqartib ishlatamiz")
        for p in posts:
            text = p.get("text", "")[:100]
            p["summary"] = text.rstrip() + ("..." if len(p.get("text", "")) > 100 else "")
        return posts

    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        print("⚠️  GEMINI_API_KEY yo'q, text'ni qisqartib ishlatamiz")
        for p in posts:
            text = p.get("text", "")[:100]
            p["summary"] = text.rstrip() + ("..." if len(p.get("text", "")) > 100 else "")
        return posts

    genai.configure(api_key=api_key)
    model = genai.GenerativeModel("gemini-2.0-flash")

    for post in posts:
        text = post.get("text", "")[:500]  # Birinchi 500 char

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
- 50-100 belgi

O'ZBEK QISQACHA:"""

        try:
            response = model.generate_content(prompt, stream=False)
            summary = response.text.strip()[:150]
            post["summary"] = summary
            print(f"✅ Summary: {text[:30]}... → {summary[:40]}...")
        except Exception as e:
            print(f"⚠️ Summarize error: {e}, text'ni qisqartib ishlatamiz")
            # Fallback: text'ni qisqartib ishlatamiz
            post["summary"] = text[:100].rstrip() + ("..." if len(text) > 100 else "")

    return posts
