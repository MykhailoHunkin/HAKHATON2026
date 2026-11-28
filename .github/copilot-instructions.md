# AI Tutor — repo instructions

Read `AGENTS.md` first: it is the single source of rules for people and agents. This file only
adds the things Copilot needs to know when it edits code in this repository.

## Stack and entry points

Python 3.11 · FastAPI · SQLAlchemy 2 (`DeclarativeBase`, `Mapped`) · Alembic · Jinja2 + HTMX ·
MySQL 8 locally via OSPanel, SQLite in tests. Single process, server-rendered pages, no SPA.

| Path | Responsibility |
|---|---|
| `app/main.py` | FastAPI app, static mount, router wiring, `lifespan` -> `init_db()` |
| `app/core/config.py` | `Settings` (pydantic-settings), read from `.env.local` |
| `app/core/db.py` | cached engine/session factory, `get_db` dependency |
| `app/models.py` | 11 SQLAlchemy tables — the whole schema |
| `app/schemas.py` | pydantic request/response models |
| `app/llm/` | `LLMProvider` abstraction: mock, scripted, OpenAI-compatible |
| `app/tutoring/policy.py` | Socratic ladder L1–L4, system prompt, fallback texts |
| `app/tutoring/guard.py` | deterministic "did the model leak the answer?" scorer |
| `app/services/tutor.py` | one chat turn: prompt -> LLM -> guard -> escalate -> persist |
| `app/services/profile.py` | learner card from prompt history, versions + evidence |
| `app/services/dashboard.py` | read models for the teacher UI |
| `app/routers/api.py` | JSON API under `/api` |
| `app/routers/ui.py` | server-rendered pages: dashboard, student card, chat |
| `scripts/ci/` | guard, tasks index, migration lint, forbidden files, smoke |
| `scripts/db/guard.py` | refuses destructive DB commands outside safe targets |
| `docs/tasks/` | task registry, one file per task, front-matter driven |

## Product invariant — do not weaken

The assistant must never hand out the finished answer, a final number, or ready-to-paste code.
That invariant is enforced in two places and tested:

- `app/tutoring/guard.py` scores answers (answer phrases, final number, code block, long monologue)
  and `TutorService.respond` regenerates a blocked answer at a higher ladder rung, then refuses.
- `tests/eval/golden_set.json` holds 18 real leaks and 18 acceptable hints; `tests/eval/` fails the
  build when recall drops below 0.85 or precision below 0.9.

Loosening the guard is a product regression, not a test fix. If a golden case is wrong, say so and
change the case deliberately in its own task.

## Conventions that will bite you

- Every branch is `task/T-NNNN-slug` and its first commit is `docs/tasks/T-NNNN-slug.md`.
  CI fails when the branch name or the task file does not match.
- Schema changes go through Alembic only. File names in `migrations/versions/` must be
  `YYYYMMDDHHMM_slug.py` — `alembic revision --autogenerate` produces a hash name, rename it.
- Destructive migrations need a marker comment: `-- allow-destructive: T-NNNN reason`.
- Tests run on SQLite and must not touch the network. `LLM_PROVIDER=mock` is the default, so any
  new LLM path needs a mock/scripted equivalent.
- `get_settings` is used directly via `Depends(get_settings)`; never wrap it in a local helper,
  otherwise `app.dependency_overrides` in tests silently stops working.
- Never read or print `.env*`. Only `.env.example` is tracked.
- Python files and templates are UTF-8 with LF. `.cmd` files must stay pure ASCII.

## Before you call something done

```powershell
.\scripts\dev.ps1 lint
.\scripts\dev.ps1 test
python scripts/ci/guard.py <branch>
```

Report "not verified" instead of guessing when a check was not run.
