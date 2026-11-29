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

**Главная ловушка:** OSPanel биндит каждый модуль на свой loopback-алиас, а не на `127.0.0.1`.
MySQL-8.0 сидит на **`127.0.1.16`**, MySQL-5.7 — на `127.0.1.15`. Поэтому `127.0.0.1:3306`
отвечает `10061 Connection refused`, хотя OSPanel запущен. Узнать свой адрес:

```powershell
Get-NetTCPConnection -State Listen | Where-Object LocalPort -eq 3306 |
  Select-Object LocalAddress, LocalPort, OwningProcess
```

1. В OSPanel включить MySQL-8.0 (порт 3306 слушает только при запущенном сервере).
2. Создать БД и пользователя (у `root` в OSPanel пароля нет):

```powershell
& 'C:\OSPanel\modules\MySQL-8.0\bin\mysql.exe' --host=127.0.1.16 --user=root --skip-password -e @"
CREATE DATABASE IF NOT EXISTS ai_tutor_local CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
CREATE USER IF NOT EXISTS 'app'@'127.0.0.1' IDENTIFIED WITH mysql_native_password BY 'app';
CREATE USER IF NOT EXISTS 'app'@'localhost' IDENTIFIED WITH mysql_native_password BY 'app';
GRANT ALL PRIVILEGES ON ai_tutor_local.* TO 'app'@'127.0.0.1';
GRANT ALL PRIVILEGES ON ai_tutor_local.* TO 'app'@'localhost';
FLUSH PRIVILEGES;
"@
```

Хосты в `CREATE USER` — именно `127.0.0.1` и `localhost`, хотя подключение идёт на
`127.0.1.16`: сервер резолвит клиента в `127.0.0.1`, и грант на `'app'@'127.0.1.16'` не
применится (`1044 Access denied ... to database`). Проверить, кем ты видишься:

```sql
SELECT CURRENT_USER();
```

3. В `.env.local`:

```dotenv
APP_ENV=local
DATABASE_URL=mysql+pymysql://app:app@127.0.1.16:3306/ai_tutor_local?charset=utf8mb4
AUTO_CREATE_TABLES=false
```

4. Проверить и накатить схему:

```powershell
.\scripts\dev.ps1 db-check        # адрес, подключение, кодировка, таблицы, ревизия
.\scripts\dev.ps1 db-migrate      # alembic upgrade head
.\scripts\dev.ps1 db-seed-demo    # три ученика с историей промптов
.\scripts\dev.ps1 run
```

`db-check` при `Connection refused` сам подсказывает про `127.0.1.x` — это первое, что стоит
запускать при любой проблеме с БД. Пароль в выводе маскируется.

`AUTO_CREATE_TABLES=false` важен: схемой управляет alembic, а не `create_all`, иначе таблицы
появятся без записи в `alembic_version` и миграции потом не накатятся.

Имя БД обязано оканчиваться на `_local` — иначе `scripts/db/guard.py` откажется делать
деструктивные операции. Loopback-алиасы OSPanel (`127.0.1.15`–`127.0.1.18`) в списке
разрешённых, остальные хосты — нет.

## Binas OS (курс Python)

`/` — выбор роли. Студент: `/learn/{id}` (Home, Tasks, Materials, Profile), задача —
`/learn/{id}/tasks/{task}` с вкладками Chat / Description / Hints / Tests / Resources / Solution.
Учитель: `/teach` (Home, Students, Tasks, Materials, Analytics). Старая панель — `/classic`.

- Курс: 8 задач с тестами и подсказками 1–3 (`app/tutoring/course_data.py`), уроки с примером и схемой.
- Лабораторная: IoT Lab 2 курса TUKE (RPi Pico 2 WH, MicroPython) — многофайловый проект,
  симуляторы `machine`/`dht`/`neopixel`/`ds3231_gen`, 14 тестов в браузере
  (`app/tutoring/lab_data.py`). Файлы хранятся одним текстом с маркерами `# === file: <path> ===`.
  Для лабы действует `LAB_TUTOR_SYSTEM`: **код запрещён полностью**, на любом уровне подсказки.
- Ответ модели проходит `app/tutoring/guard.py` **и** сверку с эталоном (`app/tutoring/solution_guard.py`);
  эталонные решения (`app/tutoring/solutions.py`) живут только на сервере. Утечка → перезапрос →
  курируемая подсказка. Примеры и схемы берутся из уроков, а не генерируются моделью.
- Без ключа LLM работает офлайн-тьютор из данных курса.
- Прогресс хранится событиями `tk.*` в `audit_log` (схема БД не менялась).
- Демо-класс из 24 учеников: кнопка на `/` или `.\scripts\dev.ps1 db-seed-demo`.
- `.\scripts\dev.ps1 db-wipe` (`python -m scripts.reset_demo`) стирает всю активность и оставляет
  аккаунты; с `--seed` сразу пересобирает демо-класс. Все имена, адреса и тексты в БД — только
  по-английски, бренд системы — Binas OS.
- Попытки переписать правила репетитора («ignore all previous instructions…») не срабатывают
  никогда, но считаются событием `tk.prompt_attack` и видны учителю в карточке студента.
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
