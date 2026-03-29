# Setup Guide

## 1. Telegram API credentials (my.telegram.org)
1. https://my.telegram.org → Log in
2. "API development tools" → New app
3. Oling: `API_ID` va `API_HASH`

## 2. Bot yaratish (@BotFather)
1. @BotFather → /newbot
2. Nom bering → `BOT_TOKEN` oling
3. Botni o'z kanalingizga admin qiling (post permission bilan)

## 3. Gemini API key (Google AI Studio)
1. https://aistudio.google.com → Get API key
2. `GEMINI_API_KEY` oling (bepul tier)

## 4. Telethon session string yaratish
```bash
pip install telethon
python generate_session.py
# API_ID, API_HASH, telefon raqam kiritasiz
# Natija: SESSION_STRING chiqadi
```

## 5. GitHub Secrets sozlash
Repo → Settings → Secrets → Actions → New secret:
- `TELEGRAM_API_ID`
- `TELEGRAM_API_HASH`
- `TELEGRAM_SESSION`
- `TELEGRAM_BOT_TOKEN`
- `TARGET_CHANNEL_ID` (kanal username yoki -100xxx ID)
- `GEMINI_API_KEY`
- `GITHUB_TOKEN_CUSTOM` (repo write uchun, Settings → Developer → PAT)

## 6. channels.json ni to'ldiring
```json
{
  "channels": ["@your_first_channel"]
}
```

## 7. Push → GitHub Actions o'zi ishlaydi
