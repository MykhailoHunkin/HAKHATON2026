---
id: T-0002
title: Приведение правил репозитория в соответствие с живой настройкой
status: merged
branch: task/T-0002-rules-align
owner: MykhailoHunkin
created: 2026-11-28
updated: 2026-11-28
stage_sha: 5f79e2d
pr: 2
---

## Цель

Документация и `.pipeline/protect-main.json` описывают правила, которые реально включены в
`MykhailoHunkin/HAKHATON2026`: на время хакатона одобрений не требуется, мерж только squash,
ветка удаляется после мержа.

## Приёмка

- [x] `.pipeline/protect-main.json` совпадает с ruleset `protect-main` на GitHub (`required_approving_review_count: 0`) — **перекрыто T-0012**, теперь `1`
- [x] `AGENTS.md`, `docs/PIPELINE.md`, `docs/DECISIONS.md` не обещают обязательное ревью — **перекрыто T-0012**, теперь обещают одно
- [x] `ci.yml` на ветке зелёный, PR смержен squash-ом, `post-merge` зелёный

## Контекст

Ruleset уже применён через API (id 28292885). Прямой push в `main` отклоняется с `GH013` —
проверено с `--no-verify`, то есть защита серверная, а не только локальным хуком.
Репозиторий приватный, участник пока один, поэтому `1` одобрение заблокировало бы все мержи.

**Не делаем:** не меняем `strict_required_status_checks_policy`, не трогаем код приложения.

## Журнал итераций

- 2026-11-28 — создана; правки AGENTS.md, PIPELINE.md, DECISIONS.md и protect-main.json.
- 2026-11-28 — PR #2 создан, CI 7/7 зелёный (5f79e2d), приёмка закрыта.
- 2026-11-28 — перекрыта задачей T-0012: добавлены Collaborators, поэтому включено обязательное ревью (`1`), выключен `strict_required_status_checks_policy`, в `protect-main.json` добавлено `require_extra_approval_for_unattributed_changes`. Утверждения этой записи про `0` одобрений больше не действуют.
