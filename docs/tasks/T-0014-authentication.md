---
id: T-0014
title: Role-based authentication and registration
status: in_progress
branch: task/T-0014-authentication
owner: MykhailoHunkin
created: 2026-11-28
updated: 2026-11-29
stage_sha:
pr:
---

## Goal

Add a clean authentication entry point with student and teacher roles, sign-in,
registration, session protection, and logout.

## Acceptance criteria

- [x] The welcome screen contains role selection instead of the old demo lists.
- [x] Sign-in and account registration forms are available in English.
- [x] Passwords are stored as PBKDF2 hashes.
- [x] Authenticated users are routed to the correct student or teacher area.
- [x] Logout clears the session and returns to the sign-in screen.
- [x] Unit and integration tests pass.
- [x] Login never writes a password hash onto an account that has none.
- [x] Teacher self-registration requires an invite code when one is configured.
- [x] Demo access (student picker, demo class seeding, `/classic`) stays reachable.
- [x] Seeded and demo accounts get a known password instead of a permanent lockout.

## Journal

- 2026-11-28: branch opened, PBKDF2 helper, welcome rewrite, login wall, migration.
- 2026-11-29: review fixes — removed account adoption on login (any password used to
  activate a hash-less account), gated teacher registration behind
  `TEACHER_INVITE_CODE`, replaced the `APP_ENV == "test"` bypass with an explicit
  `AUTH_ENABLED` flag, made `/classic` and `/demo/seed` public again, restored the
  student Tasks/Materials navigation and the teacher announcements block on the
  student home, gave seeded accounts `DEMO_PASSWORD`, and added
  `tests/integration/test_auth.py` plus login/logout coverage in `scripts/ci/smoke.py`.
