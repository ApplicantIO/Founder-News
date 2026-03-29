"""
state.py — GitHub repo'da state.json saqlash.
Bugun qaysi message ID va nechta yangilik topilganini saqlab qolish.
"""

import json
import os
import base64
from datetime import datetime
import aiohttp


async def load_state() -> dict:
    """GitHub'dan state.json o'qiydi."""
    token = os.environ.get("GH_TOKEN_CUSTOM")
    repo = os.environ.get("GH_REPO")

    if not token or not repo:
        print("⚠️  GH_TOKEN_CUSTOM yoki GH_REPO yo'q")
        return {"date": datetime.utcnow().strftime("%Y-%m-%d"), "message_id": None, "news_count": 0}

    url = f"https://api.github.com/repos/{repo}/contents/state.json"
    headers = {"Authorization": f"token {token}", "Accept": "application/vnd.github.v3+json"}

    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url, headers=headers) as resp:
                if resp.status == 404:
                    default = {"date": datetime.utcnow().strftime("%Y-%m-%d"), "message_id": None, "news_count": 0}
                    print(f"ℹ️  state.json topilmadi, default: {default}")
                    return default
                data = await resp.json()
                content = base64.b64decode(data["content"]).decode("utf-8")
                state = json.loads(content)
                print(f"✅ State loaded: {state}")
                return state
    except Exception as e:
        print(f"⚠️  State load error: {e}")
        return {"date": datetime.utcnow().strftime("%Y-%m-%d"), "message_id": None, "news_count": 0}


async def save_state(state: dict) -> bool:
    """GitHub'ga state.json yozadi."""
    token = os.environ.get("GH_TOKEN_CUSTOM")
    repo = os.environ.get("GH_REPO")

    if not token or not repo:
        print("⚠️  GH_TOKEN_CUSTOM yoki GH_REPO yo'q, state saqlanmadi")
        return False

    url = f"https://api.github.com/repos/{repo}/contents/state.json"
    headers = {"Authorization": f"token {token}", "Accept": "application/vnd.github.v3+json"}

    try:
        async with aiohttp.ClientSession() as session:
            # Avval existing SHA'ni olish (update uchun kerak)
            sha = None
            async with session.get(url, headers=headers) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    sha = data.get("sha")

            # Update state.json
            content = json.dumps(state, ensure_ascii=False, indent=2)
            encoded = base64.b64encode(content.encode("utf-8")).decode("utf-8")
            payload = {
                "message": f"Update state: {state.get('date', 'unknown')}",
                "content": encoded
            }
            if sha:
                payload["sha"] = sha

            async with session.put(url, headers=headers, json=payload) as resp:
                if resp.status in (200, 201):
                    print(f"✅ State saved to GitHub: {state}")
                    return True
                else:
                    print(f"❌ State save failed: {resp.status}")
                    return False
    except Exception as e:
        print(f"⚠️  State save error: {e}")
        return False


async def is_new_day(state: dict) -> bool:
    """Yangi kun bo'lsa True."""
    today = datetime.utcnow().strftime("%Y-%m-%d")
    state_date = state.get("date", today)
    is_new = state_date != today
    return is_new
