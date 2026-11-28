---
id: T-0002
title: SkillForge — прототип ИИ-репетитора (Next.js) в папке skillforge/
status: in_progress
branch: task/T-0002-skillforge-prototype
owner: tukovsky
created: 2026-11-28
updated: 2026-11-28
stage_sha:
pr: https://github.com/MykhailoHunkin/HAKHATON2026/pull/5
---

## Цель

Добавить в репозиторий готовый веб-прототип SkillForge: ИИ-репетитор для средней школы, который никогда не даёт готовый ответ, объясняет тему логической цепочкой, сам подбирает уровень и ведёт подсказками 1-2-3, плюс панель учителя с анализом ошибок класса.

## Приёмка

- [ ] `cd skillforge && npm install && npm run dev` открывает приложение на http://localhost:3000
- [ ] `npm run lint` и `npm run build` в `skillforge/` проходят без ошибок
- [ ] Без ключа API работает демо-режим (4 темы), сквозной сценарий ученик → учитель проходит
- [ ] Пайплайн зелёный (`all-green`); Python-приложение в `app/` не изменено

## Контекст

- Прототип написан на Next.js 15 + TypeScript отдельно от основного стека (Python/FastAPI) и лежит изолированно в `skillforge/`.
- Не трогаем `app/`, `migrations/`, `.github/`, `scripts/db/`, `pyproject.toml`, `docs/DECISIONS.md`.
- Данные прототипа хранятся в localStorage браузера, базы данных нет; класс из 25 учеников симулирован.
- ИИ: Claude через `@anthropic-ai/sdk`, ключ в `skillforge/.env.local` (не коммитится).
- Решение о том, переносить ли идеи в основной стек, остаётся за владельцем.

## Журнал итераций

- 2026-11-28 — создана; перенос готового прототипа из `tukovsky/hackathon` (ветка `claude/admiring-goodall-3vg2ar`).
- 2026-11-28 — локально: `npm run lint` и `npm run build` в `skillforge/` зелёные; `ruff`, unit, integration и eval Python-проекта зелёные; `guard.py` и `forbidden_files.py` ok. Сквозной сценарий в браузере (ученик → урок → подсказки → «Я застрял» → учитель → задание → ответ) пройден. Прототип запущен у владельца на Windows. CI в форке не запускался (Actions на форке выключены) — ждём запуск в PR.
- 2026-11-28 — PR MykhailoHunkin/HAKHATON2026#5. CI в форке (ручной запуск 46153255685): guard, lint, test, db-migrations, secrets-scan, smoke, all-green — зелёные.
