"""
poster.py — Telegram kanalga yuborish yoki edit qilish.

Qoidalar:
- Kun 00:00 da yangi message (sana bilan)
- Kun davomida yangi news kelsa → bugungi message edit
- Message 4096 dan oshsa → majburiy ikkinchi post
- Link preview O'CHIRILGAN
"""

import aiohttp
import os
import re


def escape_md(text: str) -> str:
    """MarkdownV2 uchun maxsus belgilarni escape qiladi (link ichidagilardan tashqari)."""
    special = r"\_*~`>#+=|{}.!-,"
    return re.sub(f"([{re.escape(special)}])", r"\\\1", text)


def to_markdownv2(text: str) -> str:
    """
    [channelname](url) formatini saqlab, qolgan barcha belgilarni escape qiladi.
    """
    link_pattern = re.compile(r'\[([^\]]+)\]\(([^)]+)\)')
    result = []
    last_end = 0

    for match in link_pattern.finditer(text):
        before = text[last_end:match.start()]
        result.append(escape_md(before))
        link_text = escape_md(match.group(1))
        url = match.group(2)
        result.append(f"[{link_text}]({url})")
        last_end = match.end()

    result.append(escape_md(text[last_end:]))
    return "".join(result)


async def _send(session, token, chat_id, text) -> int | None:
    """Yangi message yuboradi. message_id qaytaradi."""
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": to_markdownv2(text),
        "parse_mode": "MarkdownV2",
        "link_preview_options": {"is_disabled": True},
    }
    async with session.post(url, json=payload) as resp:
        data = await resp.json()
        if data.get("ok"):
            msg_id = data["result"]["message_id"]
            print(f"✅ Yuborildi: message_id={msg_id}")
            return msg_id
        else:
            print(f"❌ Send xatolik: {data.get('description')}")
            return None


async def _edit(session, token, chat_id, message_id, text) -> int | None:
    """Mavjud messageni edit qiladi. message_id qaytaradi."""
    url = f"https://api.telegram.org/bot{token}/editMessageText"
    payload = {
        "chat_id": chat_id,
        "message_id": message_id,
        "text": to_markdownv2(text),
        "parse_mode": "MarkdownV2",
        "link_preview_options": {"is_disabled": True},
    }
    async with session.post(url, json=payload) as resp:
        data = await resp.json()
        if data.get("ok"):
            print(f"✅ Edit qilindi: message_id={message_id}")
            return message_id
        else:
            print(f"❌ Edit xatolik: {data.get('description')}")
            return None


async def post_or_update(messages: list, message_id: int = None) -> int | None:
    """
    messages — formatter.py dan kelgan list (1 yoki 2+ qism).
    message_id — bugungi mavjud message (bo'lsa edit, bo'lmasa yangi).

    Returns: birinchi message_id (state uchun)
    """
    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    chat_id = os.environ.get("TARGET_CHANNEL_ID")

    if not token or not chat_id:
        print("⚠️  TELEGRAM_BOT_TOKEN yoki TARGET_CHANNEL_ID yo'q")
        return None

    try:
        chat_id = int(chat_id)
    except ValueError:
        pass  # @username formatida qoladi

    if not messages:
        print("⚠️  Yuborish uchun matn yo'q")
        return None

    first_msg_id = None

    async with aiohttp.ClientSession() as session:
        for i, text in enumerate(messages):
            if i == 0 and message_id:
                # Birinchi qism — bugungi messageni edit qilamiz
                print(f"✏️  Edit: message {message_id}")
                result = await _edit(session, token, chat_id, message_id, text)
                first_msg_id = result or message_id
            else:
                # Yangi message (birinchi kun yoki overflow)
                print(f"📤 Yangi message ({i+1}/{len(messages)})")
                result = await _send(session, token, chat_id, text)
                if i == 0:
                    first_msg_id = result

    return first_msg_id
