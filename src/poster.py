"""
poster.py — Yangilikni Telegram kanal'ga jo'natish yoki tahrirlash (state bilan)
"""

import aiohttp
import os
import re


def escape_md(text: str) -> str:
    """MarkdownV2 uchun maxsus belgilarni escape qiladi."""
    # [ ] ( ) ni escape qilmaymiz — ular link sintaksisi uchun kerak
    special = r"\_*~`>#+=|{}.!-"
    return re.sub(f"([{re.escape(special)}])", r"\\\1", text)


def prepare_for_markdownv2(text: str) -> str:
    """
    formatter.py chiqishini MarkdownV2 ga moslashtiradi.
    [channelname](link) formatini saqlab, boshqa belgilarni escape qiladi.
    """
    # [text](url) linklar — alohida qayta yig'amiz
    link_pattern = re.compile(r'\[([^\]]+)\]\(([^)]+)\)')
    result = []
    last_end = 0

    for match in link_pattern.finditer(text):
        # Linkdan oldingi matnni escape qilamiz
        before = text[last_end:match.start()]
        result.append(escape_md(before))

        # Linkni o'zimiz yasaymiz (link_text va url alohida)
        link_text = escape_md(match.group(1))
        url = match.group(2)  # URL escape qilinmaydi
        result.append(f"[{link_text}]({url})")
        last_end = match.end()

    # Qolgan matnni escape qilamiz
    result.append(escape_md(text[last_end:]))
    return "".join(result)


async def post_or_update(text: str, message_id: int = None) -> int:
    """
    Yangi jo'natish yoki tahrirlash.
    message_id = None → yangi xabar jo'natish
    message_id = N    → message N'ni tahrirlash
    Returns: message_id
    """
    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    chat_id = os.environ.get("TARGET_CHANNEL_ID")

    if not token or not chat_id:
        print("⚠️  TELEGRAM_BOT_TOKEN yoki TARGET_CHANNEL_ID yo'q")
        return None

    try:
        chat_id_param = int(chat_id)
    except ValueError:
        chat_id_param = chat_id

    safe_text = prepare_for_markdownv2(text)

    async with aiohttp.ClientSession() as session:
        base_url = f"https://api.telegram.org/bot{token}"

        if message_id:
            url = f"{base_url}/editMessageText"
            payload = {
                "chat_id": chat_id_param,
                "message_id": message_id,
                "text": safe_text,
                "parse_mode": "MarkdownV2",
                "disable_web_page_preview": True,
            }
            print(f"✏️  Tahrirlash: message {message_id}")
        else:
            url = f"{base_url}/sendMessage"
            payload = {
                "chat_id": chat_id_param,
                "text": safe_text,
                "parse_mode": "MarkdownV2",
                "disable_web_page_preview": True,
            }
            print("📤 Yangi xabar jo'natish")

        try:
            async with session.post(url, json=payload) as resp:
                data = await resp.json()
                if data.get("ok"):
                    new_msg_id = data["result"]["message_id"]
                    print(f"✅ Muvaffaq: message_id={new_msg_id}")
                    return new_msg_id
                else:
                    error = data.get("description", "Unknown error")
                    print(f"❌ Xatolik: {error}")
                    return None
        except Exception as e:
            print(f"❌ Network error: {e}")
            return None
