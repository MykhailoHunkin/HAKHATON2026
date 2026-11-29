---
id: T-0021
title: Student UI cleanup and profile redesign
status: in_progress
branch: task/T-0021-profile-redesign
owner: SeNpAi2407
created: 2026-11-29
updated: 2026-11-29
stage_sha:
pr:
---

## Goal

Make the student interface easier to use: dismiss announcements and local chat entries,
resize the sidebar, simplify task navigation, and present learning progress in a compact
English-language profile dashboard.

## Acceptance

- [ ] Announcements can be dismissed without deleting their database events.
- [ ] Chats can be hidden locally without losing their stored history or profile statistics.
- [ ] The sidebar can be resized and collapsed; task topics use a dropdown.
- [ ] The profile shows live progress, insights, achievements, activity, and recommendations.
- [ ] Achievement and activity details open in dismissible dialogs.
- [ ] Lint and tests pass; CI is green and `/api/version` reports the branch SHA.

## Context

This task collects the student-facing UI changes already made on the local
`profile-redesign` branch. It does not change the database schema.

## Iteration log

- 2026-11-29 — Created the task record and moved the completed UI work to a
  convention-compliant branch based on current `origin/main`.
