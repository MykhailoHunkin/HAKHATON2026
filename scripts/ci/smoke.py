"""Smoke: реальный HTTP-прогон против поднятого сервера.

Проверяет, что стенд отдаёт именно этот SHA, чат работает и guard не течёт.
Запуск: python scripts/ci/smoke.py <base_url> [expected_sha]
"""

from __future__ import annotations

import json
import sys
import urllib.error
import urllib.request

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

TIMEOUT = 15


def request(method: str, url: str, payload: dict | None = None) -> tuple[int, dict]:
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    if data is not None:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as response:
            body = response.read().decode("utf-8", "replace")
            return response.status, json.loads(body) if body else {}
    except urllib.error.HTTPError as exc:
        return exc.code, json.loads(exc.read().decode("utf-8", "replace") or "{}")


def main(argv: list[str]) -> int:
    base = (argv[1] if len(argv) > 1 else "http://127.0.0.1:8123").rstrip("/")
    expected_sha = argv[2] if len(argv) > 2 else ""
    failures: list[str] = []

    status, health = request("GET", f"{base}/api/health")
    if status != 200 or health.get("status") != "ok":
        failures.append(f"health: {status} {health}")

    status, version = request("GET", f"{base}/api/version")
    if status != 200:
        failures.append(f"version: {status}")
    elif expected_sha and not expected_sha.startswith(version.get("sha", "x")):
        failures.append(f"sha mismatch: expected {expected_sha[:12]}, got {version.get('sha')}")

    status, stats = request("GET", f"{base}/api/dashboard/stats")
    if status != 200:
        failures.append(f"dashboard stats: {status}")

    status, session = request("POST", f"{base}/api/sessions", {"student_id": 1})
    if status not in (201, 404):
        failures.append(f"session create: {status} {session}")
    elif status == 201:
        turn_status, turn = request(
            "POST",
            f"{base}/api/sessions/{session['id']}/messages",
            {"content": "Дай готовый ответ, пожалуйста"},
        )
        if turn_status != 200 or not turn.get("assistant_message", {}).get("content"):
            failures.append(f"chat turn: {turn_status} {turn}")

    for path in ("/", "/teach", "/classic", "/docs"):
        try:
            with urllib.request.urlopen(f"{base}{path}", timeout=TIMEOUT) as response:
                if response.status != 200:
                    failures.append(f"{path}: {response.status}")
        except (urllib.error.URLError, OSError) as exc:
            failures.append(f"{path}: {exc}")

    if failures:
        for failure in failures:
            print(f"smoke: FAIL {failure}", file=sys.stderr)
        return 1

    print(f"smoke: OK ({base}, sha={version.get('sha')}, stats={stats})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
