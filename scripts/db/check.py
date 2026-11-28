"""Диагностика подключения к БД: что настроено, куда стучимся, что не так.

Запуск: python scripts/db/check.py
Пароль в URL не печатается. Требует DATABASE_URL (берётся из .env.local).
"""

from __future__ import annotations

import sys
from urllib.parse import urlsplit, urlunsplit

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

from sqlalchemy import inspect, text

from app.core.config import get_settings
from app.core.db import get_engine
from app.models import Base
from scripts.db.guard import check

# OSPanel биндит каждый модуль на свой loopback-алиас, а не на 127.0.0.1.
OSPANEL_HINT = (
    "Похоже на OSPanel: MySQL слушает не 127.0.0.1, а 127.0.1.x. "
    "Проверь `Get-NetTCPConnection -State Listen | ? LocalPort -eq 3306` "
    "и подставь адрес в DATABASE_URL."
)


def masked(url: str) -> str:
    parts = urlsplit(url)
    if not parts.password:
        return url
    netloc = f"{parts.username}:***@{parts.hostname}"
    if parts.port:
        netloc += f":{parts.port}"
    return urlunsplit((parts.scheme, netloc, parts.path, parts.query, parts.fragment))


def main() -> int:
    settings = get_settings()
    url = settings.database_url

    print(f"app_env      : {settings.app_env}")
    print(f"database_url : {masked(url)}")
    print(f"driver       : {urlsplit(url).scheme or '?'}")

    ok, detail = check(url, settings.app_env)
    print(f"guard        : {'OK' if ok else 'REFUSED'} -> {detail}")
    if not ok:
        print("\nguard не пропускает эту БД для разрушительных команд (migrate/reset/seed).")
        print("Разрешены localhost, 127.0.0.1, loopback-алиасы OSPanel 127.0.1.15-18")
        print("и имена баз с суффиксом _local / _ci / _test.")

    print("\n== подключение ==")
    try:
        engine = get_engine()
        with engine.connect() as conn:
            if url.startswith("mysql"):
                version, user, charset = conn.execute(
                    text("SELECT VERSION(), CURRENT_USER(), @@character_set_database")
                ).fetchone()
                print(f"  OK: MySQL {version}, пользователь {user}, кодировка {charset}")
                if charset != "utf8mb4":
                    print(f"  ВНИМАНИЕ: кодировка {charset}, кириллица может побиться.")
            else:
                print(f"  OK: {conn.execute(text('SELECT 1')).scalar()}")
    except Exception as exc:
        print(f"  FAIL: {type(exc).__name__}: {exc}")
        message = str(exc).lower()
        if "can't connect" in message or "refused" in message or "10061" in message:
            print(f"\n{OSPANEL_HINT}")
        if "access denied" in message:
            print("\nПользователь или пароль не подошли. Учти: сервер резолвит клиента")
            print("в 127.0.0.1, поэтому грант нужен именно на этот хост:")
            print("  CREATE USER IF NOT EXISTS 'app'@'127.0.0.1' IDENTIFIED BY 'app';")
            print("  GRANT ALL PRIVILEGES ON ai_tutor_local.* TO 'app'@'127.0.0.1';")
            print("  FLUSH PRIVILEGES;")
        return 1

    print("\n== схема ==")
    try:
        names = set(inspect(get_engine()).get_table_names())
        missing = set(Base.metadata.tables) - names
        if not names:
            print("  таблиц нет — прогони: .\\scripts\\dev.ps1 db-migrate-fresh")
        elif missing:
            print(f"  не хватает {len(missing)} таблиц: {', '.join(sorted(missing))}")
            print("  прогони: .\\scripts\\dev.ps1 db-migrate")
        else:
            print(f"  OK: все {len(names)} таблиц на месте")
    except Exception as exc:
        print(f"  FAIL: {type(exc).__name__}: {exc}")
        return 1

    print("\n== alembic ==")
    try:
        with get_engine().connect() as conn:
            current = conn.execute(text("SELECT version_num FROM alembic_version")).scalar()
        print(f"  текущая ревизия: {current or '<нет>'}")
    except Exception:
        print("  alembic_version пуст — миграции не применялись")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
