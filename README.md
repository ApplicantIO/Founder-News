# 🗞 Telegram News Agent

Public Telegram kanallardan founder-relevant yangiliklar yig'ib, AI bilan filter qilib, shaxsiy kanalga digest yuboruvchi agent.

**Jami narx: $0**

## Stack
- **Telethon** — public kanallarni o'qish
- **Gemini Flash 2.0** — filter + summarize (bepul tier)
- **Telegram Bot API** — kanalga post
- **GitHub Actions** — cron + bot polling (bepul)

## Fayl tuzilmasi
```
├── main.py                          # Orchestrator
├── channels.json                    # Kanallar ro'yxati
├── generate_session.py              # Bir martalik session generator
├── requirements.txt
├── src/
│   ├── reader.py                    # Telethon reader
│   ├── filter.py                    # Gemini filter
│   ├── poster.py                    # Telegram poster
│   └── bot_commands.py              # /add /remove /list
├── .github/workflows/
│   ├── digest.yml                   # Har 3 soatda digest
│   └── bot-polling.yml              # Har 5 daqiqada command polling
└── docs/
    ├── PROJECT_BRIEF.md
    ├── ARCHITECTURE.md
    └── SETUP.md
```

## Tezkor boshlash

1. `docs/SETUP.md` ni o'qing
2. `generate_session.py` ni ishga tushiring
3. GitHub Secrets sozlang (6 ta)
4. Repo'ni push qiling → ishga tushadi

## Bot commandlari
```
/add @channel     — kanal qo'shish
/remove @channel  — kanal o'chirish
/list             — barcha kanallar
```

## Digest namunasi
```
🗞 Founder Digest — 15.01.2025 | 15:00

🔹 @techcrunch
OpenAI $6.6B investitsiya oldi. Sam Altman mablag'ni
compute va research uchun ishlatishlarini aytdi.
→ Original post

🔹 @ycombinator
YC W25 batch uchun applications ochildi. Deadline: 8-fevral.
→ Original post

#2 ta yangilik
```
