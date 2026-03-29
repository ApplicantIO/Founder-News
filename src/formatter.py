"""
formatter.py — Minimal dzen-style telegram format.

Namuna:
29-mart, 2026

MA7 Ventures sun'iy intellekt seminari o'tkazadi.
Manba: [stanbasetech](link) [pivotuzbekistan](link)
Mavzu: AI, Workshop, Investment


Financopedia oromgohi 2026 boshlandi.
Manba: [uzpitch](link)
Mavzu: Startup, Investment
"""

from datetime import datetime

TELEGRAM_MAX_LENGTH = 4096


def _uz_date() -> str:
    """29-mart, 2026 formatida bugungi sana."""
    today = datetime.now()
    months = [
        "", "yanvar", "fevral", "mart", "aprel", "may", "iyun",
        "iyul", "avgust", "sentabr", "oktabr", "noyabr", "dekabr"
    ]
    return f"{today.day}-{months[today.month]}, {today.year}"


def _format_sources(sources: list) -> str:
    """Manba: [channel1](link) [channel2](link)"""
    links = []
    for src in sources:
        channel = src.get("channel", "").lstrip("@")
        link = src.get("link", "")
        if channel and link:
            links.append(f"[{channel}]({link})")
    if not links:
        return ""
    return "Manba: " + " ".join(links)


def _format_topics(hashtags: list) -> str:
    """Mavzu: AI, Startup, Funding  (hashtagsiz, vergul bilan)"""
    topics = []
    for h in hashtags[:3]:
        clean = h.lstrip("#").strip()
        if clean:
            topics.append(clean)
    if not topics:
        return ""
    return "Mavzu: " + ", ".join(topics)


def format_single_news(post: dict) -> str:
    """Bitta yangilikni formatlaydi."""
    summary = post.get("summary", "").strip()
    if not summary:
        summary = post.get("text", "")[:120].strip()
    if not summary:
        return ""

    parts = [summary]

    sources_line = _format_sources(post.get("sources", []))
    if sources_line:
        parts.append(sources_line)

    topics_line = _format_topics(post.get("hashtags", []))
    if topics_line:
        parts.append(topics_line)

    return "\n".join(parts)


def format_digest(posts: list, date_str: str = None) -> list:
    """
    Postlarni formatlaydi va Telegram limit (4096) ga qarab
    bir yoki bir nechta message qismlarga bo'lib qaytaradi.

    Returns: list of message strings (odatda 1 ta, ko'p bo'lsa 2+)
    """
    if not posts:
        return []

    if not date_str:
        date_str = _uz_date()

    news_blocks = []
    for post in posts:
        block = format_single_news(post)
        if block:
            news_blocks.append(block)

    if not news_blocks:
        return []

    messages = []
    # Birinchi message sana bilan boshlanadi
    current_lines = [date_str, ""]
    current_len = len(date_str) + 1
    first_in_msg = True

    for block in news_blocks:
        # Newslar orasida 2 bo'sh qator (birinchisidan keyin 1 bo'shliq allaqachon bor)
        if first_in_msg:
            addition = block
            first_in_msg = False
        else:
            addition = "\n\n" + block

        if current_len + len(addition) + 2 > TELEGRAM_MAX_LENGTH:
            # Joriy message to'ldi
            messages.append("\n".join(current_lines).strip())
            # Yangi message — sanasiz davom etadi
            current_lines = [block]
            current_len = len(block)
            first_in_msg = False
        else:
            if len(current_lines) > 2:
                # Oldingi news bor — 2 bo'sh qator qo'shamiz
                current_lines.append("")
                current_lines.append(block)
            else:
                current_lines.append(block)
            current_len += len(addition)

    if current_lines:
        messages.append("\n".join(current_lines).strip())

    return messages
