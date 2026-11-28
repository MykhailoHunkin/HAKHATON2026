---
id: T-0001
title: Bootstrap: каркас проекта, CI и правила работы
status: merged
branch: task/T-0001-bootstrap
owner: MykhailoHunkin
created: 2026-11-28
updated: 2026-11-28
stage_sha: ae440dd
pr:
---

## Цель

Репозиторий, в который можно безопасно пушить с первого дня хакатона: правила в `AGENTS.md`,
CI в `.github/workflows/ci.yml`, реестр задач, защита `main`.

## Приёмка

- [x] `app/` поднимается: FastAPI + SQLAlchemy + Jinja2, `python -m scripts.dev.ps1 run`
- [x] Линт, юнит-, интеграционные тесты и eval-goldenset зелёные локально (102 теста)
- [x] `alembic upgrade head` создаёт схему с нуля
- [x] `scripts/db/guard.py` отказывает на чужом хосте и на `*_local`/`*_ci`
- [x] `scripts/ci/guard.py` проверяет имя ветки и файл задачи
- [x] `scripts/ci/tasks_index.py` строит сводку и выдаёт следующий номер
- [x] CI на GitHub зелёный (`all-green`)
- [x] Ruleset `protect-main` включён, прямой push в `main` отклонён
- [x] Задача попала в `main` bootstrap-пушем (правило `pre-push` разрешает первое создание `main`), `post-merge` прошёл

## Контекст

Стек: Python 3.11 + FastAPI + SQLAlchemy 2 + Alembic + Jinja2/HTMX.
LLM — за абстракцией `LLMProvider`; на хакатоне `LLM_PROVIDER=openai-compatible` и
`LLM_BASE_URL=https://api.telit-hackathon2026.com/v1`.

Ядро продукта — `app/tutoring/guard.py` (не даёт прямых ответов) и
`app/services/profile.py` (карточка ученика из истории промптов).

## Журнал итераций

- 2026-11-28 — создана; каркас приложения, тесты, миграция, скрипты guard/lint/index.
- 2026-11-28 — CI зелёный, ruleset protect-main включён (id 28292885), прямой push в main отклоняется (GH013); задача попала в main bootstrap-пушем, без PR.
