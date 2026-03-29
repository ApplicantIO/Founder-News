"""
formatter.py — Minimal dzen-style telegram format (siqilgan)
"""

from datetime import datetime


def format_digest(posts: list[dict], date_str: str = None) -> str:
    """Posts'ni minimal dzen-style message qilish."""
    if not posts:
        return ""

    if not date_str:
        today = datetime.now()
        # 29-mart, 2026 format (O'zbek tili)
        months = ["", "yanvar", "fevral", "mart", "aprel", "may", "iyun", 
                  "iyul", "avgust", "sentabr", "oktabr", "noyabr", "dekabr"]
        month = months[today.month]
        date_str = f"{today.day}-{month}, {today.year}"

    lines = [date_str, ""]  # Date + empty line

    for post in posts:
        # Summary (required)
        summary = post.get("summary", "")
        if not summary:
            summary = post.get("text", "")[:100]
        
        if not summary:
            continue

        # Add summary
        lines.append(summary.strip())

        # Sources [channelname] [channelname]
        sources = post.get("sources", [])
        if sources:
            source_links = []
            for src in sources:
                channel = src.get("channel", "")
                link = src.get("link", "")
                if channel and link:
                    # Clean channel name
                    channel_clean = channel.lstrip("@")
                    source_links.append(f"[{channel_clean}]({link})")
            
            if source_links:
                lines.append(" ".join(source_links))

        # Hashtags #hashtag #hashtag
        hashtags = post.get("hashtags", [])
        if hashtags:
            tag_list = []
            for h in hashtags:
                if not h.startswith("#"):
                    tag_list.append(f"#{h}")
                else:
                    tag_list.append(h)
            
            if tag_list:
                lines.append(" ".join(tag_list[:3]))  # Max 3 hashtags

        # Empty line between posts
        lines.append("")

    return "\n".join(lines).strip()
