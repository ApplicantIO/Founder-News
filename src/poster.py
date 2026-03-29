"""
poster.py — Yangilikni Telegram kanal'ga jo'natish yoki tahrirlash (state bilan)
"""

import aiohttp
import os


async def post_or_update(text: str, message_id: int = None) -> int:
    """
    Yangi jo'natish yoki tahrirlash.
    message_id = None → yangi xabar jo'natish
    message_id = N → message N'ni tahrirlash
    Returns: message_id (\tahrirlash'da shunga o'xshash bo'ladi)
    """
    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    chat_id = os.environ.get("TARGET_CHANNEL_ID")

    if not token or not chat_id:
        print("⚠️  TELEGRAM_BOT_TOKEN yoki TARGET_CHANNEL_ID yo'q")
        return None

    # Handle both @channelname and numeric IDs
    try:
        # Try to convert to int (numeric ID)
        chat_id_param = int(chat_id)
    except ValueError:
        # Keep as string (@channelname format)
        chat_id_param = chat_id

    async with aiohttp.ClientSession() as session:
        base_url = f"https://api.telegram.org/bot{token}"

        if message_id:
            # Tahrirlash
            url = f"{base_url}/editMessageText"
            payload = {
                "chat_id": chat_id_param,
                "message_id": message_id,
                "text": text,
                "parse_mode": "Markdown",
            }
            print(f"✏️  Tahrirlash: message {message_id}")
        else:
            # Yangi jo'natish
            url = f"{base_url}/sendMessage"
            payload = {
                "chat_id": chat_id_param,
                "text": text,
                "parse_mode": "Markdown",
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
