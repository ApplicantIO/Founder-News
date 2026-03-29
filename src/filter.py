"""
filter.py — Gemini Flash 2.0 orqali postlarni filter va summarize qiladi.
Barcha postlar BITTA API call'da yuboriladi (rate limit himoyasi).
"""

import json
import os
import google.generativeai as genai


# Sozlamalar
RELEVANCE_THRESHOLD = int(os.getenv("RELEVANCE_THRESHOLD", "6"))  # 1-10
MAX_POSTS_TO_FILTER = int(os.getenv("MAX_POSTS_TO_FILTER", "80"))  # Token limit uchun


SYSTEM_PROMPT = """Sen tajribali startup media kuratorisan.
Vazifang: founder, CEO, product builder uchun eng muhim yangiliklar tanlash.

QOIDALAR:
- Faqat quyidagi mavzulardagi postlarni tanlaysan:
  * Startup, venture capital, funding rounds
  * AI va texnologiya yangiliklari
  * Product launch, pivot, shutdown
  * Founder hikoyalari, intervyu, darslar
  * Bozor trendlari, raqobat tahlili
  * O'zbekiston va Markaziy Osiyo tech ekotizimi

- TANLAMAYDIGAN postlar:
  * Reklama va promotion
  * Sport, siyosat, ko'ngilochar
  * Kanalga subscribe qilish so'rovlari
  * Tugallanmagan yoki mazmunsiz postlar

CHIQISH FORMATI (faqat JSON, hech qanday markdown yoki izoh yo'q):
{
  "selected": [
    {
      "channel": "@kanalnom",
      "link": "https://t.me/...",
      "summary": "2-3 jumlada aniq va qisqa xulosa. Eng muhim faktlar.",
      "score": 8
    }
  ]
}

Agar mos post bo'lmasa: {"selected": []}"""


def build_user_prompt(posts: list[dict]) -> str:
    """Postlardan Gemini uchun prompt yasaydi."""
    lines = [f"Quyidagi {len(posts)} ta postni tahlil qil:\n"]

    for i, post in enumerate(posts[:MAX_POSTS_TO_FILTER], 1):
        lines.append(
            f"[{i}] Kanal: {post['channel']}\n"
            f"Link: {post['link']}\n"
            f"Matn: {post['text'][:600]}\n"
            f"---"
        )

    lines.append(f"\nFaqat score >= {RELEVANCE_THRESHOLD} bo'lganlarni qaytar.")
    return "\n".join(lines)


def filter_and_summarize(posts: list[dict]) -> list[dict]:
    """Gemini Flash bilan postlarni filter + summarize qiladi."""
    if not posts:
        print("⚠️  Filter: post yo'q, o'tkazib yuborildi")
        return []

    api_key = os.environ["GEMINI_API_KEY"]
    genai.configure(api_key=api_key)

    model = genai.GenerativeModel(
        model_name="gemini-2.0-flash",
        system_instruction=SYSTEM_PROMPT,
    )

    user_prompt = build_user_prompt(posts)

    print(f"🤖 Gemini'ga {min(len(posts), MAX_POSTS_TO_FILTER)} ta post yuborilmoqda...")

    try:
        response = model.generate_content(
            user_prompt,
            generation_config=genai.GenerationConfig(
                temperature=0.2,       # Deterministik natija
                max_output_tokens=4096,
            ),
        )

        raw = response.text.strip()

        # JSON tozalash (ba'zan ```json ... ``` keladi)
        if raw.startswith("```"):
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
        raw = raw.strip()

        data = json.loads(raw)
        selected = data.get("selected", [])

        print(f"✅ Gemini: {len(posts)} postdan {len(selected)} ta tanlandi\n")
        return selected

    except json.JSONDecodeError as e:
        print(f"❌ Gemini JSON parse xatoligi: {e}")
        print(f"Raw response: {response.text[:300]}")
        return []
    except Exception as e:
        print(f"❌ Gemini xatoligi: {e}")
        return []


if __name__ == "__main__":
    # Test
    from dotenv import load_dotenv
    load_dotenv()

    test_posts = [
        {
            "channel": "@test",
            "link": "https://t.me/test/1",
            "text": "OpenAI just raised $6.6B at $157B valuation. This is the largest VC round in history. Sam Altman said they plan to use funds for compute and research.",
        }
    ]
    result = filter_and_summarize(test_posts)
    print(json.dumps(result, ensure_ascii=False, indent=2))
