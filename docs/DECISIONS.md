# Решения проекта

Одна строка на решение, которое переживает отдельную задачу. Формат:
`YYYY-MM-DD — T-NNNN — решение — почему`.

- 2026-11-28 — T-0001 — Backend: FastAPI + SQLAlchemy 2 + Alembic, серверный рендеринг Jinja2 + HTMX — один процесс, быстрый MVP, ноль CORS-боли, 5 человек с Python.
- 2026-11-28 — T-0001 — LLM за абстракцией `LLMProvider`; провайдер хакатона `https://api.telit-hackathon2026.com/v1` подключается как OpenAI-совместимый — не привязываемся к вендору, тесты идут на mock.
- 2026-11-28 — T-0001 — БД: MySQL 8.0 локально (OSPanel), SQLite в тестах — миграции Alembic одинаковы для обеих.
- 2026-11-28 — T-0001 — «Не давать готовый ответ» реализуется детерминированным guard-ом + лестницей подсказок L1–L4 — проверяемо тестами без сети, объяснимо на демо.
- 2026-11-28 — T-0001 — Профиль `hackathon-lite`: `all-green` = guard + lint + unit + integration + migrate-fresh + secrets-scan — время хакатона дороже полного набора.
- 2026-11-28 — T-0001 — Стенда нет; смоук идёт против `docker`-независимого сервера в раннере, демо — с одной машины QA — Docker на машинах команды не установлен.
- 2026-11-28 — T-0001 — Первый push в `main` (bootstrap-коммит) сделан напрямую, до включения ruleset — репозиторий пустой, PR создать не из чего. Ruleset включается сразу после первого прогона CI, чтобы check `all-green` уже существовал.
- 2026-11-28 — T-0001 — `require_code_owner_review: false` в ruleset — `CODEOWNERS` содержит заглушку `@OWNER`; включаем после подстановки реальных логинов, иначе мержи зависнут.
- 2026-11-28 — T-0001 — Версии actions подняты до `checkout@v7` / `setup-python@v7` / `gitleaks-action@v3` / `github-script@v9` — Node 20 снят с раннеров GitHub 2026-09-16, старые мажоры падают без флага `ACTIONS_ALLOW_USE_UNSECURE_NODE_VERSION`.
- 2026-11-28 — T-0001 — `GITLEAKS_ENABLE_COMMENTS: 'false'` в `ci.yml` — workflow работает с `permissions: contents: read`, комментарий в PR от gitleaks даёт 403 и красит job.
- 2026-11-28 — T-0001 — `pre-push` пропускает push в `main` только когда `remote_sha` из одних нулей (ветки в remote нет) — иначе bootstrap-пуш невозможен, а документация его требует.

