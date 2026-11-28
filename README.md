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

В `.env.local`:

```dotenv
LLM_PROVIDER=openai-compatible
LLM_BASE_URL=https://api.telit-hackathon2026.com/v1
LLM_API_KEY=<ключ>
LLM_MODEL=<имя модели>
```

Проверить, что gateway отвечает и какие модели отдаёт:

```powershell
.\scripts\dev.ps1 llm-check
```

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
реестр задач — [docs/tasks/](docs/tasks/), решения — [docs/DECISIONS.md](docs/DECISIONS.md).

Ветка = задача: `task/T-NNNN-slug`. В `main` только через PR и зелёный `all-green`.

## Прототип SkillForge (`skillforge/`)

Отдельный веб-прототип на Next.js + TypeScript (задача T-0002): уроки логической цепочкой, авто-выбор уровня, лестница подсказок 1-2-3 без готовых ответов, «Я застрял» → учителю, карточки навыков, стрик и ачивки, панель учителя с ошибками по шагам и ИИ-сводкой. Не зависит от Python-приложения.

```bash
cd skillforge
npm install
npm run dev   # http://localhost:3000
```

Подробности и демо-сценарий — в `skillforge/README.md`.
