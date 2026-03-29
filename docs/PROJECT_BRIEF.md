# Telegram News Agent — Project Brief

## Maqsad
Public Telegram kanallardan founder-relevant yangiliklar yig'ib, AI bilan filter/summarize qilib, shaxsiy kanalga digest sifatida yuboruvchi agent bot.

## Flow
```
GitHub Actions Cron (har 3 soatda)
    → reader.py   : Public kanallardan so'nggi postlar
    → filter.py   : Gemini Flash — relevance filter + summarize
    → poster.py   : Telegram Bot API — kanalga digest yuborish
```

## Stack
| Komponent       | Tool               | Narx   |
|-----------------|--------------------|--------|
| Cron            | GitHub Actions     | Bepul  |
| Kanal o'qish    | Telethon (MTProto) | Bepul  |
| AI filter       | Gemini Flash 2.0   | Bepul  |
| Post yuborish   | Telegram Bot API   | Bepul  |
| Session saqlash | GitHub Secrets     | Bepul  |
| Kanal boshqaruv | Bot polling (long) | Bepul* |

*Railway/Render free tier yoki GitHub Actions long-poll variant

## Jami narx: $0

## Kanal qo'shish
`/add @channelname` → channels.json yangilanadi → keyingi cron'da ishlaydi

## Digest formati
```
🗞 Founder Digest | 15:00

🔹 @techcrunch
AI startup $10M seed oldi. Founder ex-Google.
→ t.me/techcrunch/12345

🔹 @ycombinator
YC W25 batch uchun applications ochildi.
→ t.me/ycombinator/6789
```
