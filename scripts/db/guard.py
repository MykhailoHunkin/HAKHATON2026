"""Refuses destructive DB work unless it targets a throwaway local database."""

import os
import sys
from urllib.parse import urlsplit

ALLOWED_HOSTS = {
    "",
    "localhost",
    "127.0.0.1",
    "::1",
    "host.docker.internal",
    # OSPanel gives every module its own loopback alias instead of 127.0.0.1.
    "127.0.1.15",
    "127.0.1.16",
    "127.0.1.17",
    "127.0.1.18",
}
LOCAL_SUFFIXES = ("_local", "_ci", "_test")


def parse_database_url(url: str) -> tuple[str, str, str]:
    parts = urlsplit(url)
    if parts.scheme.startswith("sqlite"):
        path = parts.path or (url.split("///")[-1] if "///" in url else "")
        return "sqlite", "", path.lstrip("/")
    return parts.hostname or "", (parts.path or "").lstrip("/").split("?")[0], parts.scheme


def check(url: str, app_env: str) -> tuple[bool, str]:
    scheme, _, _ = parse_database_url(url)
    if scheme == "sqlite":
        database = parse_database_url(url)[2]
        if app_env != "local" and not database.strip("/.:"):
            return False, "sqlite database without explicit path"
        if app_env not in {"local", "ci", "test"}:
            return False, f"APP_ENV={app_env!r} is not allowed for destructive commands"
        return True, f"sqlite:{database or ':memory:'}"

    host, database, scheme = parse_database_url(url)
    if app_env not in {"local", "ci", "test"}:
        return False, f"APP_ENV={app_env!r} is not allowed for destructive commands"
    if host not in ALLOWED_HOSTS:
        return False, f"host {host!r} is not local"
    if not database.endswith(LOCAL_SUFFIXES):
        return False, f"database {database!r} must end with one of {LOCAL_SUFFIXES}"
    return True, f"{scheme}://{host}/{database}"


def main(argv: list[str]) -> int:
    action = argv[1] if len(argv) > 1 else "check"
    if action not in {"check", "reset", "fresh", "drop", "seed-reset"}:
        print("usage: guard.py [check|reset|fresh|drop|seed-reset]", file=sys.stderr)
        return 2

    url = os.getenv("DATABASE_URL", "")
    app_env = os.getenv("APP_ENV", "local")
    if not url:
        print("guard: DATABASE_URL is not set", file=sys.stderr)
        return 2

    ok, detail = check(url, app_env)
    if not ok:
        print(f"guard: REFUSED ({action}) -> {detail}", file=sys.stderr)
        return 1

    print(f"guard: OK ({action}) -> {detail}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
