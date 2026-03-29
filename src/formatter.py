"""
formatter.py — Yangilikni dzen-style minimal telegram format qilish
"""

from datetime import datetime


def format_digest(posts: list[dict], date_str: str = None) -> str:
    """Posts'ni minimal telegram message qilish."""
    if not posts:
        return ""

    if not date_str:
        today = datetime.now()
        # 29-mart, 2026 format (O'zbek tili)
        months = ["", "yanvar", "fevral", "mart", "aprel", "may", "iyun", 
                  "iyul", "avgust", "sentabr", "oktabr", "noyabr", "dekabr"]
        month = months[today.month]
        date_str = f"{today.day}-{month}, {today.year}"

    lines = [f"📰 {date_str}\n"]

    for i, post in enumerate(posts, 1):
        # Summary yoki text'dan qisqacha
        summary = post.get("summary") or post.get("text", "")[:100]
        if not summary:
            continue
            
        sources = post.get("sources", [])
        hashtags = post.get("hashtags", [])

        # Qisqacha
        lines.append(f"{summary}")

        # Source links markdown format [channel](link)
        source_links = []
        for src in sources:
            channel = src.get("channel", "")
            link = src.get("link", "")
            if channel and link:
                # @channel'ni name sifatida ishlatamiz
                channel_display = channel.lstrip("@") if channel.startswith("@") else channel
                source_links.append(f"[{channel_display}]({link})")

        if source_links:
            lines.append(" ".join(source_links))

        # Hashtags
        if hashtags:
            tag_list = []
            for h in hashtags:
                # # qo'shish agar yo'q bo'lsa
                if h.startswith("#"):
                    tag_list.append(h)
                else:
                    tag_list.append(f"#{h}")
            if tag_list:
                lines.append(" ".join(tag_list))

        lines.append("")  # Boʻsh satr

    return "\n".join(lines).strip()
