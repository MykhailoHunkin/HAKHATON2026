---
id: T-0011
title: Tukey Tutor на стеке проекта (курс Python, чат-тьютор, панель учителя)
status: in_progress   # backlog | in_progress | on_stage | needs_rework | merged | cancelled
branch: task/T-0011-tukey-tutor
owner: tukovsky
created: 2026-11-28
updated: 2026-11-28
stage_sha:
pr:
---

## Цель

Перенести прототип Tukey Tutor (Next.js, ветка `task/T-0002-skillforge-prototype` в форке
`tukovsky/HAKHATON2026`, папка `tukey-tutor/` — только как спецификация) на стек проекта:
FastAPI + SQLAlchemy 2 + Jinja2 + HTMX. UI и промпты на английском, тёмная тема с зелёными акцентами.

## Приёмка

- [ ] Курс из 8 задач Python (тесты, подсказки 1–3, материалы), эталонные решения только на сервере
- [ ] Студент: Home, Tasks (Active/Completed/Drafts, поиск), задача с вкладками
      Chat/Description/Hints/Tests/Resources/Solution, Materials, Profile
- [ ] Чат-действия (hint, simpler, diagram, check, similar, why, example, teach) и протоколы
      (idle, повторные просьбы ответа, серия провалов, «ok/got it»)
- [ ] Ответ LLM проходит `app/tutoring/guard.py` (без изменений) **и** проверку на утечку
      эталонного решения; при утечке — перезапрос, затем курируемая подсказка
- [ ] Учитель: Home (KPI, таблица, CSV, рассылка), Students (+карточка), Tasks (дедлайны),
      Materials, Analytics (провалы по тестам, типы ошибок, застрявшие, AI-сводка, вопросы)
- [ ] LLM только через `LLMProvider`; все тесты на mock
- [ ] `tests/eval` и `guard.py` не изменены
- [ ] Пайплайн зелёный, SHA в `/api/version` совпадает с SHA ветки, смоук прошёл

## Контекст

Без одобрения владельца (MykhailoHunkin) не трогаем `migrations/`, `pyproject.toml`,
`docs/DECISIONS.md`, CDN для Pyodide/Chart.js/Mermaid. Подтверждения на 2026-11-28 нет, поэтому:

- схема БД не меняется: задачи курса — строки `assignments`, чат по задаче — `chat_sessions`,
  прогоны/подсказки/код/дедлайны/практика — события в `audit_log`, вопросы — `teacher_feedback`;
- шаблоны лежат под существующими масками package-data, JS встроен в шаблоны;
- графики — серверный SVG, схемы — HTML-шаги; Pyodide подключается только если задан `PYODIDE_URL`
  (по умолчанию пусто — запуск тестов в браузере выключен с понятным сообщением).

Ветка запушена в форк `tukovsky`: сессия агента не может получить push-доступ к upstream
(одноимённый репозиторий уже подключён). Перенос в upstream — владельцем.

Предлагаемые строки для `docs/DECISIONS.md` (добавить после одобрения):

- T-0011 — Ответ тьютора проходит два guard-а: общий `guard.check` и сверку с эталонным решением
  задачи — общий guard не знает задачу, сверка ловит пересказ решения inline.
- T-0011 — Разобранные примеры и схемы берутся из курируемых материалов, а не генерируются LLM —
  `guard.check` блокирует любой код-блок от 2 строк, ослаблять его нельзя.
- T-0011 — Код ученика выполняется только в браузере (Pyodide в Web Worker) — запуск чужого кода
  на сервере небезопасен.
- T-0011 — До миграции прогресс хранится событиями `audit_log` — миграции требуют одобрения владельца.

## Журнал итераций

- 2026-11-28 — создана; номер проверен `tasks_index.py` по веткам форка и upstream (T-0010 занят PR #11).
