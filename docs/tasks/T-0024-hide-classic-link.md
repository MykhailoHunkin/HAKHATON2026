---
id: T-0024
title: Hide the classic dashboard link on a public stand
status: in_progress   # backlog | in_progress | on_stage | needs_rework | merged | cancelled
branch: task/T-0024-hide-classic-link
owner: tukovsky
created: 2026-11-29
updated: 2026-11-29
stage_sha:
pr:
---

## Goal

On the welcome page the "Classic dashboard" link is hidden when the app runs on a public
stand (`APP_ENV` other than `local`/`test`), so the old unauthenticated panel is not
advertised to visitors. Locally the link stays, for convenience.

## Acceptance criteria

- [x] The welcome page hides the `/classic` link when `APP_ENV` is not `local`/`test`.
- [x] Locally and in tests the link is still shown.
- [x] Unit and integration tests pass; ruff clean.

## Context

Cosmetic only, by request: this hides the link, it does NOT block the routes. The
`/classic`, `/students/<id>` and `/chat/<id>` routes stay reachable by direct URL even on a
public stand, so anyone who knows the path can still open the old panel without logging in.
Closing those routes behind auth or `APP_ENV` is a separate, larger task and was explicitly
left out here.

## Journal

- 2026-11-29 — created: `_demo_ctx` exposes `classic_enabled`, welcome template gates the
  link behind it, test for both environments.
