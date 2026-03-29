"""
bot_commands.py — Telegram bot command handler (admin only).

Commandlar:
  /add @user1, @user2   — kanallarni tasdiq bilan qo'shish
  /remove @user1, @user2 — kanallarni tasdiq bilan o'chirish
  /list                 — barcha kanallar ro'yxati

Oqim:
  1. Admin command yozadi
  2. Bot ro'yxat + "Tasdiqlaysizmi?" + [✅ Ha] [❌ Yo'q] tugmalar
  3. Admin ✅ bosadi → GitHub'ga yoziladi
  4. Admin ❌ bosadi → bekor qilinadi
"""

import asyncio
import base64
import json
import os
import time

import aiohttp

TG_API = "https://api.telegram.org/bot{token}/{method}"
ADMIN_USER_ID = int(os.environ.get("ADMIN_USER_ID", "0"))


# ─── Telegram helpers ──────────────────────────────────────────────────────────

async def tg_send(session, token, chat_id, text, reply_markup=None):
    url = TG_API.format(token=token, method="sendMessage")
    payload = {
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "HTML",
    }
    if reply_markup:
        payload["reply_markup"] = json.dumps(reply_markup)
    async with session.post(url, json=payload) as resp:
        data = await resp.json()
        return data.get("result", {}).get("message_id")


async def tg_edit(session, token, chat_id, message_id, text):
    """Inline keyboard olib tashlanadi, matn yangilanadi."""
    url = TG_API.format(token=token, method="editMessageText")
    payload = {
        "chat_id": chat_id,
        "message_id": message_id,
        "text": text,
        "parse_mode": "HTML",
        "reply_markup": json.dumps({"inline_keyboard": []}),
    }
    async with session.post(url, json=payload) as resp:
        return await resp.json()


async def tg_answer_callback(session, token, callback_query_id, text=""):
    url = TG_API.format(token=token, method="answerCallbackQuery")
    await session.post(url, json={"callback_query_id": callback_query_id, "text": text})


async def tg_get_chat(session, token, username):
    """Kanal display name olish uchun."""
    url = TG_API.format(token=token, method="getChat")
    async with session.post(url, json={"chat_id": username}) as resp:
        data = await resp.json()
        if data.get("ok"):
            return data["result"].get("title") or data["result"].get("first_name") or username
    return username


async def tg_get_updates(session, token, offset=0):
    url = TG_API.format(token=token, method="getUpdates")
    try:
        async with session.get(
            url, params={"offset": offset, "timeout": 25}
        ) as resp:
            data = await resp.json()
            return data.get("result", [])
    except Exception:
        return []


# ─── GitHub helpers ────────────────────────────────────────────────────────────

async def gh_get_channels(session, repo, token):
    """channels.json o'qiydi. (channels_list, sha) qaytaradi."""
    url = f"https://api.github.com/repos/{repo}/contents/channels.json"
    headers = {
        "Authorization": f"token {token}",
        "Accept": "application/vnd.github.v3+json",
    }
    async with session.get(url, headers=headers) as resp:
        data = await resp.json()
        content = base64.b64decode(data["content"]).decode("utf-8")
        channels = json.loads(content).get("channels", [])
        return channels, data["sha"]


async def gh_save_channels(session, repo, token, channels, sha, commit_msg):
    """channels.json ni GitHub'ga yozadi."""
    url = f"https://api.github.com/repos/{repo}/contents/channels.json"
    headers = {
        "Authorization": f"token {token}",
        "Accept": "application/vnd.github.v3+json",
    }
    content = json.dumps({"channels": sorted(set(channels))}, ensure_ascii=False, indent=2)
    encoded = base64.b64encode(content.encode()).decode()
    payload = {"message": commit_msg, "content": encoded, "sha": sha}
    async with session.put(url, headers=headers, json=payload) as resp:
        return resp.status in (200, 201)


# ─── Channel name resolver ─────────────────────────────────────────────────────

def parse_channels(arg: str) -> list:
    """
    "/add @user1, @user2" → ["@user1", "@user2"]
    Vergul yoki bo'shliq bilan ajratilgan bo'lishi mumkin.
    """
    parts = [p.strip().strip(",") for p in arg.replace(",", " ").split()]
    result = []
    for p in parts:
        if p:
            if not p.startswith("@"):
                p = "@" + p
            result.append(p)
    return result


# ─── Pending confirmations storage (in-memory) ────────────────────────────────
# { message_id: { "action": "add"|"remove", "channels": [...], "sha": "..." } }
pending = {}


# ─── Command handlers ──────────────────────────────────────────────────────────

async def handle_add(session, token, chat_id, arg, repo, gh_token):
    if not arg:
        await tg_send(session, token, chat_id,
                      "❗ Kanal username kiriting.\nMisol: <code>/add @channel1, @channel2</code>")
        return

    new_channels = parse_channels(arg)
    if not new_channels:
        await tg_send(session, token, chat_id, "❗ To'g'ri username topilmadi.")
        return

    channels, sha = await gh_get_channels(session, repo, gh_token)
    already = [c for c in new_channels if c in channels]
    to_add = [c for c in new_channels if c not in channels]

    if not to_add:
        await tg_send(session, token, chat_id,
                      "ℹ️ Barcha kanallar allaqachon ro'yxatda:\n" +
                      "\n".join(f"• {c}" for c in already))
        return

    # Ro'yxat + tasdiqlash tugmalari
    lines = ["➕ <b>Qo'shiladigan kanallar:</b>\n"]
    for c in to_add:
        lines.append(f"• {c}")
    if already:
        lines.append(f"\n<i>Allaqachon bor: {', '.join(already)}</i>")
    lines.append("\n✅ Tasdiqlaysizmi?")

    markup = {
        "inline_keyboard": [[
            {"text": "✅ Ha, qo'sh", "callback_data": "confirm_add"},
            {"text": "❌ Yo'q",      "callback_data": "cancel"},
        ]]
    }
    msg_id = await tg_send(session, token, chat_id, "\n".join(lines), reply_markup=markup)
    if msg_id:
        pending[msg_id] = {"action": "add", "channels": to_add, "sha": sha}


async def handle_remove(session, token, chat_id, arg, repo, gh_token):
    if not arg:
        await tg_send(session, token, chat_id,
                      "❗ Kanal username kiriting.\nMisol: <code>/remove @channel1, @channel2</code>")
        return

    rem_channels = parse_channels(arg)
    if not rem_channels:
        await tg_send(session, token, chat_id, "❗ To'g'ri username topilmadi.")
        return

    channels, sha = await gh_get_channels(session, repo, gh_token)
    exists = [c for c in rem_channels if c in channels]
    not_found = [c for c in rem_channels if c not in channels]

    if not exists:
        await tg_send(session, token, chat_id,
                      "ℹ️ Ro'yxatda topilmadi:\n" +
                      "\n".join(f"• {c}" for c in not_found))
        return

    lines = ["🗑 <b>O'chiriladigan kanallar:</b>\n"]
    for c in exists:
        lines.append(f"• {c}")
    if not_found:
        lines.append(f"\n<i>Topilmadi: {', '.join(not_found)}</i>")
    lines.append("\n✅ Tasdiqlaysizmi?")

    markup = {
        "inline_keyboard": [[
            {"text": "✅ Ha, o'chir", "callback_data": "confirm_remove"},
            {"text": "❌ Yo'q",       "callback_data": "cancel"},
        ]]
    }
    msg_id = await tg_send(session, token, chat_id, "\n".join(lines), reply_markup=markup)
    if msg_id:
        pending[msg_id] = {"action": "remove", "channels": exists, "sha": sha}


async def handle_list(session, token, chat_id, repo, gh_token):
    channels, _ = await gh_get_channels(session, repo, gh_token)
    if not channels:
        await tg_send(session, token, chat_id, "📭 Ro'yxat hozircha bo'sh.")
        return

    lines = [f"📋 <b>Kanallar ro'yxati</b> ({len(channels)} ta)\n"]
    for ch in sorted(channels):
        # Display name olishga urinib ko'ramiz, bo'lmasa username
        name = ch.lstrip("@")
        lines.append(f"{name}\n{ch}")

    await tg_send(session, token, chat_id, "\n\n".join(
        [lines[0]] + lines[1:]
    ))


# ─── Callback handler ──────────────────────────────────────────────────────────

async def handle_callback(session, token, callback_query, repo, gh_token):
    cq_id = callback_query["id"]
    data = callback_query.get("data", "")
    msg = callback_query.get("message", {})
    chat_id = msg.get("chat", {}).get("id")
    message_id = msg.get("message_id")
    user_id = callback_query.get("from", {}).get("id")

    # Faqat admin
    if ADMIN_USER_ID and user_id != ADMIN_USER_ID:
        await tg_answer_callback(session, token, cq_id, "⛔ Ruxsat yo'q.")
        return

    pend = pending.get(message_id)

    if data == "cancel" or not pend:
        await tg_answer_callback(session, token, cq_id, "Bekor qilindi.")
        await tg_edit(session, token, chat_id, message_id, "❌ Amal bekor qilindi.")
        pending.pop(message_id, None)
        return

    action = pend["action"]
    channels_to_change = pend["channels"]
    sha = pend["sha"]

    # Eng yangi SHA olish (concurrent edit xavfi)
    current_channels, fresh_sha = await gh_get_channels(session, repo, gh_token)

    if action == "add" and data == "confirm_add":
        new_list = list(set(current_channels + channels_to_change))
        ok = await gh_save_channels(session, repo, gh_token, new_list, fresh_sha,
                                    f"Add: {', '.join(channels_to_change)}")
        if ok:
            added_str = "\n".join(f"• {c}" for c in channels_to_change)
            await tg_answer_callback(session, token, cq_id, "✅ Qo'shildi!")
            await tg_edit(session, token, chat_id, message_id,
                          f"✅ <b>Qo'shildi:</b>\n{added_str}")
        else:
            await tg_answer_callback(session, token, cq_id, "❌ Xatolik")
            await tg_edit(session, token, chat_id, message_id, "❌ GitHub'ga yozishda xatolik.")

    elif action == "remove" and data == "confirm_remove":
        new_list = [c for c in current_channels if c not in channels_to_change]
        ok = await gh_save_channels(session, repo, gh_token, new_list, fresh_sha,
                                    f"Remove: {', '.join(channels_to_change)}")
        if ok:
            removed_str = "\n".join(f"• {c}" for c in channels_to_change)
            await tg_answer_callback(session, token, cq_id, "🗑 O'chirildi!")
            await tg_edit(session, token, chat_id, message_id,
                          f"🗑 <b>O'chirildi:</b>\n{removed_str}")
        else:
            await tg_answer_callback(session, token, cq_id, "❌ Xatolik")
            await tg_edit(session, token, chat_id, message_id, "❌ GitHub'ga yozishda xatolik.")

    pending.pop(message_id, None)


# ─── Main polling loop ─────────────────────────────────────────────────────────

async def poll(duration_seconds: int = 240):
    """
    GitHub Actions tomonidan har 5 daqiqada chaqiriladi.
    4 daqiqa (240s) davomida update'larni tinglaydi.
    """
    token = os.environ["TELEGRAM_BOT_TOKEN"]
    repo = os.environ["GH_REPO"]
    gh_token = os.environ["GH_TOKEN_CUSTOM"]

    offset = 0
    start = time.time()
    print(f"🤖 Bot polling boshlandi ({duration_seconds}s)...")

    async with aiohttp.ClientSession() as session:
        while time.time() - start < duration_seconds:
            updates = await tg_get_updates(session, token, offset)

            for update in updates:
                offset = update["update_id"] + 1

                # ── Callback query (tugma bosildi) ──
                if "callback_query" in update:
                    cq = update["callback_query"]
                    user_id = cq.get("from", {}).get("id")
                    if ADMIN_USER_ID and user_id != ADMIN_USER_ID:
                        await tg_answer_callback(session, token, cq["id"], "⛔ Ruxsat yo'q.")
                        continue
                    await handle_callback(session, token, cq, repo, gh_token)
                    continue

                # ── Message command ──
                msg = update.get("message", {})
                if not msg:
                    continue

                user_id = msg.get("from", {}).get("id")
                chat_id = msg.get("chat", {}).get("id")
                text = (msg.get("text") or "").strip()

                if not text:
                    continue

                # Faqat admin
                if ADMIN_USER_ID and user_id != ADMIN_USER_ID:
                    await tg_send(session, token, chat_id, "⛔ Ruxsat yo'q.")
                    continue

                # Command parse: "/add@botname arg" → command="/add", arg="arg"
                parts = text.split(None, 1)
                command = parts[0].lower().split("@")[0]
                arg = parts[1].strip() if len(parts) > 1 else ""

                if command == "/add":
                    await handle_add(session, token, chat_id, arg, repo, gh_token)
                elif command == "/remove":
                    await handle_remove(session, token, chat_id, arg, repo, gh_token)
                elif command == "/list":
                    await handle_list(session, token, chat_id, repo, gh_token)
                elif command in ("/start", "/help"):
                    help_text = (
                        "🤖 <b>Founder News Bot</b>\n\n"
                        "<b>Commandlar:</b>\n"
                        "/add @channel — kanal qo'shish\n"
                        "/add @ch1, @ch2 — bir nechta kanal\n\n"
                        "/remove @channel — kanal o'chirish\n"
                        "/remove @ch1, @ch2 — bir nechta\n\n"
                        "/list — barcha kanallar ro'yxati"
                    )
                    await tg_send(session, token, chat_id, help_text)

            if not updates:
                await asyncio.sleep(1)

    print("✅ Polling tugadi.")


if __name__ == "__main__":
    from dotenv import load_dotenv
    load_dotenv()
    asyncio.run(poll(duration_seconds=240))
