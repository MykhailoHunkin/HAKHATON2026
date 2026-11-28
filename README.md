# AI Tutor — учебный ассистент, который не даёт готовых ответов

Хакатон MVP: ИИ-помощник для учебных заведений.

- **Не выдаёт готовые ответы** — лестница подсказок L1→L4 + детерминированный guard, который
  блокирует ответы с финальным числом, готовым кодом и «вот решение», и перегенерирует ответ.
- **Сохраняет историю промптов** ученика (`messages`, `message_events`) — полный аудит, включая
  каждое срабатывание guard-а.
- **Собирает карточку личности** ученика из его промптов: уровень, сильные стороны, типичные
  заблуждения, стиль обращения за помощью, самостоятельность. С версиями и **ссылками на
  конкретные сообщения**, чтобы учитель видел, откуда вывод.
- **Обратная связь** учителя/ментора: заметки, флаги, похвала.

## Стек

Python 3.11 · FastAPI · SQLAlchemy 2 · Alembic · Jinja2 + HTMX · MySQL 8 (локально OSPanel) · SQLite в тестах.

LLM за абстракцией `app/llm/base.py:LLMProvider`. Провайдер закрывает любой OpenAI-совместимый
endpoint; провайдер хакатона `https://api.telit-hackathon2026.com/v1` подключается конфигом.

## Быстрый старт (Windows)

**Новичкам — сначала [docs/ONBOARDING.md](docs/ONBOARDING.md):** клонирование, запуск, архитектура,
правила, как брать задачу.

```powershell
cd C:\Users\Mike\Desktop\Hakaton
.\scripts\dev.ps1 install          # venv + зависимости
Copy-Item .env.example .env.local  # затем вписать LLM_API_KEY
.\scripts\dev.ps1 run              # http://127.0.0.1:8000
```

Заполнить демо-данными (3 ученика, диалоги, карточки):

```powershell
.\scripts\dev.ps1 db-migrate
.\scripts\dev.ps1 db-seed-demo
```

Без ключа LLM работает `LLM_PROVIDER=mock` — офлайн-заглушка, отвечает сократовскими вопросами.
Это дефолт, поэтому демо и тесты не зависят от сети.

## Подключить LLM хакатона

Нужно ровно две вещи: **ключ** и **имя модели**. Оба вписываются в `.env.local` (файл в
`.gitignore`, в репозиторий и в чат не попадает).

```dotenv
LLM_PROVIDER=openai-compatible
LLM_BASE_URL=https://api.telit-hackathon2026.com/v1
LLM_API_KEY=<ключ>
LLM_MODEL=deepseek-v4.1-flash
LLM_MAX_TOKENS=1200
LLM_PROFILE_MAX_TOKENS=3000
```

Проверить, что gateway отвечает:

```powershell
.\scripts\dev.ps1 llm-check
```

Скрипт печатает маскированный ключ, список моделей, **реальный ответ модели** с расходом
токенов и вердикт guard-а на этом ответе. Он делает 3 вещи по порядку и говорит, что именно
сломалось:

| Симптом в `llm-check` | Что означает |
|---|---|
| `403` + `HTML-страница` + `Cloudflare` | блокировка на стороне CDN, а не API — сеть/VPN/IP |
| `403` + `JSON` | ключ не принят: пустой, просрочен или без прав на модель |
| `404` | `LLM_BASE_URL` без `/v1` или `LLM_MODEL` не существует |
| `422` | шлюз не знает такую модель |
| `401` | ключ не передан вовсе |
| `empty content … reasoning_tokens` | модель потратила весь бюджет на размышление — подними `LLM_MAX_TOKENS` |

**Reasoning-модели.** `deepseek-v4.1-flash`, `glm-5.3-flash` и `gpt-oss-120b` сначала думают, и
эти токены списываются из того же `max_tokens`. При маленьком бюджете шлюз возвращает `200` с
**пустым** `content` и `finish_reason: length` — то есть ассистент молча отказывает, а профиль
ученика молча падает в эвристику. Поэтому бюджеты вынесены в настройки:
`LLM_MAX_TOKENS=1200` для ответов ассистента и `LLM_PROFILE_MAX_TOKENS=3000` для карточки.
Если видишь `empty content` — поднимай первое число, а не меняй модель.

Модель на момент настройки: `deepseek-v4.1-flash`. Полный список отдаёт `llm-check`.

**Как понять, что модель реально включилась:** `GET /api/version` отдаёт `llm_model` и
`llm_configured: true`. Если включить `openai-compatible` без ключа, при старте в лог уйдёт
предупреждение, а каждый ход чата запишет событие `llm_error` — ассистент будет вежливо
отказывать, но причина будет видна.

## MySQL 8 в OSPanel

1. В OSPanel включить MySQL-8.0 (порт 3306 слушает только при запущенном сервере).
2. Создать БД и пользователя:

```sql
CREATE DATABASE ai_tutor_local CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
CREATE USER 'app'@'127.0.0.1' IDENTIFIED BY 'app';
GRANT ALL PRIVILEGES ON ai_tutor_local.* TO 'app'@'127.0.0.1';
FLUSH PRIVILEGES;
```

3. В `.env.local` раскомментировать строку MySQL:

```dotenv
DATABASE_URL=mysql+pymysql://app:app@127.0.0.1:3306/ai_tutor_local?charset=utf8mb4
```

4. `.\scripts\dev.ps1 db-migrate`

Имя БД обязано оканчиваться на `_local` — иначе `scripts/db/guard.py` откажется делать
деструктивные операции.

## Tukey Tutor (курс Python)

`/` — выбор роли. Студент: `/learn/{id}` (Home, Tasks, Materials, Profile), задача —
`/learn/{id}/tasks/{task}` с вкладками Chat / Description / Hints / Tests / Resources / Solution.
Учитель: `/teach` (Home, Students, Tasks, Materials, Analytics). Старая панель — `/classic`.

- Курс: 8 задач с тестами и подсказками 1–3 (`app/tutoring/course_data.py`), уроки с примером и схемой.
- Ответ модели проходит `app/tutoring/guard.py` **и** сверку с эталоном (`app/tutoring/solution_guard.py`);
  эталонные решения (`app/tutoring/solutions.py`) живут только на сервере. Утечка → перезапрос →
  курируемая подсказка. Примеры и схемы берутся из уроков, а не генерируются моделью.
- Без ключа LLM работает офлайн-тьютор из данных курса.
- Прогресс хранится событиями `tk.*` в `audit_log` (схема БД не менялась).
- Демо-класс из 24 учеников: кнопка на `/` или `.\scripts\dev.ps1 db-seed-demo`.
- Тесты кода выполняются в браузере (Pyodide в Web Worker, лимит 6 секунд). Включается переменной
  `PYODIDE_URL` (базовый URL дистрибутива со слэшем на конце); по умолчанию выключено. CDN — только
  с одобрения владельца; можно положить свою копию Pyodide в `app/static/pyodide/` и указать
  `PYODIDE_URL=/static/pyodide/`.

## API

| Метод | Путь | Что делает |
|---|---|---|
| GET | `/api/health` | liveness |
| GET | `/api/version` | SHA коммита, окружение, провайдер |
| POST | `/api/sessions` | создать диалог |
| POST | `/api/sessions/{id}/messages` | ход ученика → ответ тьютора (с guard) |
| GET | `/api/sessions/{id}/messages` | история промптов |
| POST | `/api/students/{id}/profile` | пересобрать карточку (`?force=true`) |
| GET | `/api/students/{id}/profile` | текущая карточка |
| GET | `/api/students/{id}/profile/versions` | история версий карточки |
| POST/GET | `/api/feedback` | обратная связь учителя |
| GET | `/api/dashboard/stats` | сводка |

UI: `/` — панель учителя, `/students/{id}` — карточка + история + фидбек, `/chat/{id}` — чат.

## Тесты

```powershell
.\scripts\dev.ps1 test        # unit + integration + eval
.\scripts\dev.ps1 lint
.\scripts\dev.ps1 ci          # то, что гоняет пайплайн
```

`tests/eval/golden_set.json` — 18 «утечек» и 18 «подсказок». Метрики: recall ≥ 0.85,
precision ≥ 0.9. Падение = регресс продукта.

## Процесс разработки

Правила — [AGENTS.md](AGENTS.md), устройство пайплайна — [docs/PIPELINE.md](docs/PIPELINE.md),
реестр задач — [docs/tasks/](docs/tasks/), решения — [docs/DECISIONS.md](docs/DECISIONS.md),
онбординг для команды — [docs/ONBOARDING.md](docs/ONBOARDING.md).

Ветка = задача: `task/T-NNNN-slug`. В `main` только через PR и зелёный `all-green`.
