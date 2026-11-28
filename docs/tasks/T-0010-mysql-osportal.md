---
id: T-0010
title: Работа на локальном MySQL 8.0 из OSPanel
status: merged
branch: task/T-0010-mysql-osportal
owner: MykhailoHunkin
created: 2026-11-28
updated: 2026-11-28
stage_sha: cf544087b1aa
pr: 11
---

## Цель

Проект запускался только на SQLite. Локальный MySQL 8.0 из OSPanel был настроен, но
подключиться к нему не получалось: OSPanel биндит MySQL-8.0 на loopback-алиас **`127.0.1.16`**,
а не на `127.0.0.1`, поэтому любой запрос на `127.0.0.1:3306` падал с `10061 Connection
refused` при работающем сервере. Дополнительно `scripts/db/guard.py` блокировал такой хост для
миграций, то есть даже при верном адресе схема не накатилась бы.

## Приёмка

- [x] `scripts/db/guard.py` пропускает loopback-алиасы OSPanel `127.0.1.15`–`127.0.1.18`
- [x] `guard.py` по-прежнему отказывает на внешние хосты, `prod`-окружение и базы без суффикса
      `_local`/`_ci`/`_test`
- [x] `.\scripts\dev.ps1 db-check` показывает адрес, подключение, кодировку, таблицы и ревизию
      alembic, маскируя пароль
- [x] При `Connection refused` `db-check` подсказывает про `127.0.1.x`
- [x] `alembic upgrade head` создаёт на MySQL 8.0 все 12 таблиц
- [x] `scripts/seed.py` наполняет MySQL, кириллица не бьётся (utf8mb4)
- [x] `uvicorn` отдаёт `/api/version`, `/api/dashboard/stats` и UI-чат с записью в MySQL
- [x] `AUTO_CREATE_TABLES=false` в `.env.local` — схемой управляет alembic
- [x] README и `.env.example` описывают реальные адреса OSPanel
- [x] `pytest` и `ruff` зелёные

## Контекст

- MySQL-8.0 `C:\OSPanel\modules\MySQL-8.0` → `127.0.1.16:3306`, `utf8mb4_0900_ai_ci`, root без
  пароля.
- MySQL-5.7 → `127.0.1.15:3306`, **не трогаем**: на нём лежат чужие базы (`bazos_db`,
  `farmavitash_shop`, `limamo_2025_new2` и другие).
- Пользователь приложения: `app`@`127.0.1.16` / `app`, права только на `ai_tutor_local`.
- Тесты по-прежнему идут на SQLite в памяти: быстрые и без внешних зависимостей.

**Не делаем:** переезд тестов на MySQL, docker-compose, автоматическое создание БД из
приложения. Это отдельные задачи.

## Журнал итераций

- 2026-11-28 — создана.
- 2026-11-28 — guard пропускает алиасы OSPanel, добавлен db-check, CI гоняет alembic на реальном mysql:8.0; 120 тестов, CI 7/7.
