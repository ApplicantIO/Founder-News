"""
bot_commands.py — Telegram bot command handler.
/add, /remove, /list — channels.json ni GitHub API orqali yangilaydi.

GitHub Actions "bot-polling" workflow tomonidan chaqiriladi.
"""

import asyncio
import base64
import json
import os
import time

import aiohttp

# Telegram API
TG_API = "https://api.telegram.org/bot{token}/{method}"

# Bot admin (faqat shu user commandlar bera oladi)
ADMIN_USER_ID = int(os.environ.get("ADMIN_USER_ID", "0"))


# ─── GitHub API helpers ────────────────────────────────────────────────────────

async def github_get_file(session: aiohttp.ClientSession, repo: str, path: str, token: str):
    """GitHub'dan file o'qiydi. (content, sha) qaytaradi."""
    url = f"https://api.github.com/repos/{repo}/contents/{path}"
    headers = {"Authorization": f"token {token}", "Accept": "application/vnd.github.v3+json"}

    async with session.get(url, headers=headers) as resp:
        data = await resp.json()
        content = base64.b64decode(data["content"]).decode("utf-8")
        return content, data["sha"]


async def github_update_file(
    session: aiohttp.ClientSession,
    repo: str, path: str, token: str,
    content: str, sha: str, message: str,
):
    """GitHub'dagi faylni yangilaydi."""
    url = f"https://api.github.com/repos/{repo}/contents/{path}"
    headers = {"Authorization": f"token {token}", "Accept": "application/vnd.github.v3+json"}

    encoded = base64.b64encode(content.encode("utf-8")).decode("utf-8")
    payload = {"message": message, "content": encoded, "sha": sha}

    async with session.put(url, headers=headers, json=payload) as resp:
        return resp.status in (200, 201)


# ─── Channels helpers ──────────────────────────────────────────────────────────

async def load_channels_github(session, repo, token):
    content, sha = await github_get_file(session, repo, "channels.json", token)
    data = json.loads(content)
    return data.get("channels", []), sha


async def save_channels_github(session, repo, token, channels, sha, msg):
    content = json.dumps({"channels": sorted(set(channels))}, ensure_ascii=False, indent=2)
    return await github_update_file(session, repo, "channels.json", token, content, sha, msg)


# ─── Telegram helpers ──────────────────────────────────────────────────────────

async def tg_send(session, token, chat_id, text):
    url = TG_API.format(token=token, method="sendMessage")
    await session.post(url, json={"chat_id": chat_id, "text": text, "parse_mode": "HTML"})


async def tg_get_updates(session, token, offset=0):
    url = TG_API.format(token=token, method="getUpdates")
    async with session.get(url, params={"offset": offset, "timeout": 30}) as resp:
        data = await resp.json()
        return data.get("result", [])


# ─── Command handlers ──────────────────────────────────────────────────────────

async def handle_add(session, token, chat_id, arg, repo, gh_token):
    if not arg.startswith("@"):
        arg = "@" + arg
    channels, sha = await load_channels_github(session, repo, gh_token)
    if arg in channels:
        await tg_send(session, token, chat_id, f"ℹ️ <b>{arg}</b> allaqachon ro'yxatda.")
        return
    channels.append(arg)
    ok = await save_channels_github(session, repo, gh_token, channels, sha, f"Add channel {arg}")
    if ok:
        await tg_send(session, token, chat_id, f"✅ <b>{arg}</b> qo'shildi.")
    else:
        await tg_send(session, token, chat_id, "❌ Xatolik yuz berdi.")


async def handle_remove(session, token, chat_id, arg, repo, gh_token):
    if not arg.startswith("@"):
        arg = "@" + arg
    channels, sha = await load_channels_github(session, repo, gh_token)
    if arg not in channels:
        await tg_send(session, token, chat_id, f"ℹ️ <b>{arg}</b> ro'yxatda yo'q.")
        return
    channels.remove(arg)
    ok = await save_channels_github(session, repo, gh_token, channels, sha, f"Remove channel {arg}")
    if ok:
        await tg_send(session, token, chat_id, f"🗑 <b>{arg}</b> o'chirildi.")
    else:
        await tg_send(session, token, chat_id, "❌ Xatolik yuz berdi.")


async def handle_list(session, token, chat_id, repo, gh_token):
    channels, _ = await load_channels_github(session, repo, gh_token)
    if not channels:
        await tg_send(session, token, chat_id, "📭 Ro'yxat bo'sh.")
        return
    text = "📋 <b>Kanallar ro'yxati:</b>\n" + "\n".join(f"• {c}" for c in sorted(channels))
    await tg_send(session, token, chat_id, text)


# ─── Main polling loop ─────────────────────────────────────────────────────────

async def poll(duration_seconds: int = 240):
    """
    duration_seconds davomida update'larni polling qiladi.
    GitHub Actions'dan chaqiriladi: har 5 daqiqada 4 daqiqa ishlaydi.
    """
    token = os.environ["TELEGRAM_BOT_TOKEN"]
    repo = os.environ["GH_REPO"]          # "username/repo"
    gh_token = os.environ["GH_TOKEN_CUSTOM"]

    offset = 0
    start = time.time()

    print(f"🤖 Bot polling started ({duration_seconds}s)...")

    async with aiohttp.ClientSession() as session:
        while time.time() - start < duration_seconds:
            updates = await tg_get_updates(session, token, offset)

            for update in updates:
                offset = update["update_id"] + 1
                msg = update.get("message", {})
                user_id = msg.get("from", {}).get("id")
                chat_id = msg.get("chat", {}).get("id")
                text = msg.get("text", "").strip()

                # Faqat admin
                if ADMIN_USER_ID and user_id != ADMIN_USER_ID:
                    await tg_send(session, token, chat_id, "⛔ Ruxsat yo'q.")
                    continue

                if not text:
                    continue

                parts = text.split(None, 1)
                command = parts[0].lower().split("@")[0]  # /add@botname → /add
                arg = parts[1].strip() if len(parts) > 1 else ""

                if command == "/add" and arg:
                    await handle_add(session, token, chat_id, arg, repo, gh_token)
                elif command == "/remove" and arg:
                    await handle_remove(session, token, chat_id, arg, repo, gh_token)
                elif command == "/list":
                    await handle_list(session, token, chat_id, repo, gh_token)
                elif command == "/start" or command == "/help":
                    help_text = (
                        "🤖 <b>News Agent Bot</b>\n\n"
                        "/add @channel — kanal qo'shish\n"
                        "/remove @channel — kanal o'chirish\n"
                        "/list — barcha kanallar\n"
                    )
                    await tg_send(session, token, chat_id, help_text)

            if not updates:
                await asyncio.sleep(1)

    print("✅ Polling session tugadi.")


if __name__ == "__main__":
    from dotenv import load_dotenv
    load_dotenv()
    asyncio.run(poll(duration_seconds=240))
