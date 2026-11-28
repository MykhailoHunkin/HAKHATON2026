---
id: T-0014
title: Role-based authentication and registration
status: in_progress
branch: task/T-0014-authentication
owner: MykhailoHunkin
created: 2026-11-28
updated: 2026-11-28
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
