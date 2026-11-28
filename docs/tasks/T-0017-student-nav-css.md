---
id: T-0017
title: Вернуть студенту ссылки Tasks и Materials
status: in_progress
branch: task/T-0017-student-nav-css
owner: MykhailoHunkin
created: 2026-11-29
updated: 2026-11-29
stage_sha:
pr:
---

## Цель

В сайдбаре ученика снова видны «Tasks» и «Materials». PR #18 убрал их из шаблона,
при восстановлении выяснилось, что вдобавок они скрыты CSS-правилом
`.sidebar:has(a[href^="/learn/"]) .nav a[href*="/tasks"] { display: none; }`.
Ссылки в разметке были, но пользователь их не видел.

## Приёмка

- [ ] На `/learn/{id}` в сайдбаре видны AI Tutor, Tasks, Materials, Profile
- [ ] `/learn/{id}/tasks` и `/learn/{id}/materials` открываются из сайдбара
- [ ] Пайплайн зелёный, SHA в `/api/version` совпадает с SHA ветки
- [ ] Миграции БД не требуются

## Контекст

Правило в `app/static/css/tukey.css` прятало ссылки, хотя шаблон их рендерил.
Из-за `:has()` и `display: none` это не ловилось тестами на текст страницы:
HTML содержал нужные href, проверки проходили, а в браузере ссылок не было.

## Журнал итераций

- 2026-11-29 — создана, правило удалено.
