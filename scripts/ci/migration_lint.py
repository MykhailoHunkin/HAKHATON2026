"""Fails on destructive migration statements that lack an explicit approval marker."""

import re
import sys
from pathlib import Path

MIGRATIONS_DIR = Path(__file__).resolve().parents[2] / "migrations" / "versions"
MARKER = re.compile(
    r"(?:--|#)\s*-*\s*allow-destructive:\s*T-\d{4}\s+\S+", re.IGNORECASE
)
DESTRUCTIVE = re.compile(
    r"\b(DROP\s+TABLE|DROP\s+COLUMN|TRUNCATE|DELETE\s+FROM\s+\w+\s*(?:;|$))", re.IGNORECASE
)
NAME_RE = re.compile(r"^\d{12}_[a-z0-9_]+\.py$")


def main() -> int:
    if not MIGRATIONS_DIR.exists():
        print("migration-lint: no migrations directory, nothing to check")
        return 0

    errors: list[str] = []
    files = sorted(p for p in MIGRATIONS_DIR.glob("*.py") if p.name != "__init__.py")
    for path in files:
        if not NAME_RE.match(path.name):
            errors.append(f"{path.name}: name must be YYYYMMDDHHMM_slug.py")
        text = path.read_text(encoding="utf-8")
        for match in DESTRUCTIVE.finditer(text):
            line_start = text.rfind("\n", 0, match.start()) + 1
            line_end = text.find("\n", match.start())
            line = text[line_start : line_end if line_end != -1 else len(text)]
            if not MARKER.search(line):
                errors.append(
                    f"{path.name}: destructive statement without marker "
                    f"-- allow-destructive: T-NNNN reason -> {line.strip()[:80]}"
                )

    for error in errors:
        print(f"migration-lint: {error}", file=sys.stderr)

    print(f"migration-lint: checked {len(files)} files, {len(errors)} problems")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
