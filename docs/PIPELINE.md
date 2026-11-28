# Пайплайн

Как устроена разработка. Полный источник правил — `AGENTS.md`, фреймворк — в чате хакатона.

## Ветки

`main` защищён: только PR, squash, зелёный `all-green`. На время хакатона одобрений не требуется
(в репозитории один участник); вернуть `1` в `.pipeline/protect-main.json` и в Settings → Rules,
когда сокомандники добавлены в Collaborators.
Рабочая ветка — `task/T-NNNN-slug`. Номер сквозной, не переиспользуется.

Локальный `pre-push` (включён через `core.hooksPath=scripts/git`) разрешает только ветки
`task/*` и **однократное создание** `main` в пустом remote — для bootstrap-коммита.
Любое обновление `main` с локальной машины отклоняется ещё до сети.

## Как создать задачу

```powershell
git fetch --all --prune
python scripts/ci/tasks_index.py          # покажет следующий номер
git switch -c task/T-0002-chat-streaming
copy docs\tasks\_template.md docs\tasks\T-0002-chat-streaming.md
# заполнить front-matter и «Приёмку», затем первый коммит
git add docs/tasks/T-0002-chat-streaming.md
git commit -m "T-0002: файл задачи"
git push -u origin task/T-0002-chat-streaming
```

CI падает, если ветка не `task/T-NNNN-slug` или в ней нет `docs/tasks/T-NNNN-*.md`.

## Что гоняет CI (`.github/workflows/ci.yml`)

| Job | Что проверяет |
|---|---|
| `guard` | имя ветки, файл задачи, запрещённые файлы и секреты |
| `lint` | ruff + импорт приложения |
| `test` | unit + integration + eval-goldenset guard-а |
| `db-migrations` | линтер миграций + миграции с нуля + сверка схемы |
| `secrets-scan` | gitleaks по истории |
| `smoke` | поднять сервер, `/api/version` = SHA, чат отвечает |
| `all-green` | единственная обязательная проверка в ruleset |

После merge в `main` запускается `post-merge.yml`: полный набор + issue при красном.

## Локально

```powershell
.\scripts\dev.ps1 ci      # lint + tests + build
.\scripts\dev.ps1 tasks   # сводка задач и следующий номер
.\scripts\dev.ps1 gate    # проверка имени ветки и файла задачи
.\scripts\dev.ps1 llm-check  # список моделей на gateway (нужен LLM_API_KEY)
```

## Правила, которые нельзя обходить

- `all-green` красный → мержа нет. Не отключать тест, а чинить причину.
- Секреты только в `.env.local` (в `.gitignore`) и в GitHub Secrets.
- Деструктивные миграции — с маркером `-- allow-destructive: T-NNNN причина`.
- Ослабление guard-а (`app/tutoring/guard.py`, `tests/eval/`) — регресс продукта.

## Откат

Revert через новый PR. `git push --force` в `main` невозможен (ruleset).
