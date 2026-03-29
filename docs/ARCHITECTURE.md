# Architecture Decisions

## ADR-001: Telethon session string (GitHub Secrets)
**Muammo:** Telethon persistent session talab qiladi, GitHub Actions stateless.
**Yechim:** `StringSession` — bitta string sifatida Secrets'da saqlanadi.
**Natija:** Har run'da session qayta tiklanadi, login kerak emas.

## ADR-002: Barcha postlar bitta Gemini call'da
**Muammo:** Ko'p API call → rate limit xavfi.
**Yechim:** Barcha kanallardan postlar yig'ilib, bitta prompt'da Gemini'ga yuboriladi.
**Natija:** 1 run = 1 Gemini call. 8 run/day << 1500 limit.

## ADR-003: channels.json — repo ichida
**Muammo:** DB kerak emas, sodda bo'lishi kerak.
**Yechim:** Repo'dagi JSON file. Bot `/add` → GitHub API orqali file yangilanadi.
**Natija:** Version history + soddalik.

## ADR-004: GitHub Actions as Cron
**Muammo:** Server kerak emas.
**Yechim:** `schedule` trigger — `0 */3 * * *`
**Natija:** 2000 min/oy bepul, bizga ~240 run/oy kerak (~5 min/run = 1200 min).

## ADR-005: Bot polling — GitHub Actions (long-poll workaround)
**Muammo:** `/add` commandlar uchun persistent bot kerak.
**Yechim:** Alohida GitHub Actions workflow — har 5 daqiqada 4 daqiqa polling.
**Natija:** 0$ + hech qanday server kerak emas.
