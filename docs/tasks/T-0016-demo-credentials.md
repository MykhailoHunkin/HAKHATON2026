---
id: T-0016
title: Show real demo credentials on the sign-in page
status: in_progress
branch: task/T-0016-demo-credentials
owner: MykhailoHunkin
created: 2026-11-29
updated: 2026-11-29
stage_sha:
pr:
---

## Цель

Страница входа должна показывать те демо-аккаунты, которые реально есть в базе,
вместо жёстко прописанных `@tukey.demo` адресов. На MySQL-стенде лежат аккаунты
`teacher@school.demo` и `@student.demo`, поэтому подсказка врала.

## Приёмка

- [ ] `/` на стенде показывает e-mail учителя и ученика из БД и пароль стенда
- [ ] Подсказка не показывается, когда демо-аккаунтов нет или включён не локальный env
- [ ] Пайплайн зелёный, SHA в `/api/version` совпадает с SHA ветки
- [ ] Миграции БД не требуются

## Контекст

Правка внутри `_demo_ctx` в `app/routers/tukey.py`: источником демо-подсказки
становятся `tukey_store.teacher()` и первый ученик вместо поиска по суффиксу
`@tukey.demo`. Пароль берётся из `DEMO_PASSWORD`.

## Журнал итераций

- 2026-11-29 — создана, правка внесена.
