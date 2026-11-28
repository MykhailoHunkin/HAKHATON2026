"""Smoke: реальный HTTP-прогон против поднятого сервера.

Проверяет, что стенд отдаёт именно этот SHA, чат работает и guard не течёт.
Запуск: python scripts/ci/smoke.py <base_url> [expected_sha]
"""

from __future__ import annotations

import http.cookiejar
import json
import sys
import urllib.error
import urllib.parse
import urllib.request

from app.core.config import get_settings

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

TIMEOUT = 15

COOKIES = http.cookiejar.CookieJar()


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


OPENER = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(COOKIES))
# Login/logout answer with 303 and must not be followed here: the Location header
# is the assertion, and cookies still need to be captured.
RAW_OPENER = urllib.request.build_opener(
    urllib.request.HTTPCookieProcessor(COOKIES), _NoRedirect
)


def request(method: str, url: str, payload: dict | None = None) -> tuple[int, dict]:
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    if data is not None:
        req.add_header("Content-Type", "application/json")
    try:
        with OPENER.open(req, timeout=TIMEOUT) as response:
            body = response.read().decode("utf-8", "replace")
            return response.status, json.loads(body) if body else {}
    except urllib.error.HTTPError as exc:
        return exc.code, json.loads(exc.read().decode("utf-8", "replace") or "{}")


def login(base: str, role: str, email: str, password: str) -> tuple[int, str]:
    """POST the login form; returns (status, Location header)."""
    form = urllib.parse.urlencode(
        {"role": role, "email": email, "password": password}
    ).encode()
    req = urllib.request.Request(f"{base}/auth/login", data=form, method="POST")
    req.add_header("Content-Type", "application/x-www-form-urlencoded")
    try:
        with RAW_OPENER.open(req, timeout=TIMEOUT) as response:
            return response.status, response.headers.get("Location", "")
    except urllib.error.HTTPError as exc:
        return exc.code, exc.headers.get("Location", "") if exc.headers else ""


def page_status(base: str, path: str) -> int:
    try:
        with OPENER.open(f"{base}{path}", timeout=TIMEOUT) as response:
            return response.status
    except urllib.error.HTTPError as exc:
        return exc.code
    except (urllib.error.URLError, OSError):
        return 0


def final_path(base: str, path: str) -> str:
    """Follow redirects and report the path that was finally served."""
    try:
        with OPENER.open(f"{base}{path}", timeout=TIMEOUT) as response:
            return urllib.parse.urlparse(response.geturl()).path
    except urllib.error.HTTPError as exc:
        return urllib.parse.urlparse(exc.geturl() or path).path


def logout(base: str) -> None:
    req = urllib.request.Request(f"{base}/auth/logout", data=b"", method="POST")
    try:
        with RAW_OPENER.open(req, timeout=TIMEOUT):
            pass
    except (urllib.error.URLError, OSError):
        pass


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

    for path in ("/", "/classic", "/docs"):
        status = page_status(base, path)
        if status != 200:
            failures.append(f"{path}: {status}")

    # Страницы учителя и ученика закрыты логином: без сессии редиректит на вход.
    for path in ("/teach", "/learn/1"):
        final = final_path(base, path)
        if final != "/":
            failures.append(f"{path} without login: landed on {final} (expected /)")

    password = get_settings().demo_password
    for role, email in (("teacher", "smoke@teacher.demo"), ("student", "smoke@student.demo")):
        status, location = login(base, role, email, password)
        if status != 303 or not location:
            failures.append(f"{role} login: {status} {location}")
            continue
        home = page_status(base, location)
        if home != 200:
            failures.append(f"{role} home {location}: {home}")
        logout(base)

    if failures:
        for failure in failures:
            print(f"smoke: FAIL {failure}", file=sys.stderr)
        return 1

    print(f"smoke: OK ({base}, sha={version.get('sha')}, stats={stats})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
