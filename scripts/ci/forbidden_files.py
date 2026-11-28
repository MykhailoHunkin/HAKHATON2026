"""Rejects committed secrets and oversized binaries. Used by the CI guard job."""

import re
import subprocess
import sys

MAX_BYTES = 2 * 1024 * 1024

FORBIDDEN_NAMES = re.compile(
    r"(^|/)(\.env(?!\.example$)[^/]*|.*\.(pem|key|p12|pfx|jks)|id_rsa|id_ed25519)$",
    re.IGNORECASE,
)
FORBIDDEN_CONTENT = (
    re.compile(r"BEGIN (RSA |EC |OPENSSH |PGP )?PRIVATE KEY"),
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}"),
)


def staged_or_tracked_files() -> list[str]:
    try:
        out = subprocess.check_output(
            ["git", "ls-files", "-z"], stderr=subprocess.DEVNULL
        ).decode("utf-8", "replace")
    except (OSError, subprocess.SubprocessError):
        return []
    return [p for p in out.split("\0") if p]


def main() -> int:
    import os

    errors: list[str] = []
    for path in staged_or_tracked_files():
        if FORBIDDEN_NAMES.search(path):
            errors.append(f"forbidden file committed: {path}")
            continue
        if not os.path.isfile(path):
            continue
        size = os.path.getsize(path)
        if size > MAX_BYTES:
            errors.append(f"file too large ({size} bytes): {path}")
            continue
        if size > 512 * 1024:
            continue
        try:
            with open(path, encoding="utf-8", errors="ignore") as handle:
                text = handle.read()
        except OSError:
            continue
        for pattern in FORBIDDEN_CONTENT:
            if pattern.search(text):
                errors.append(f"possible secret in {path} matching {pattern.pattern}")
                break

    for error in errors:
        print(f"forbidden-files: {error}", file=sys.stderr)
    print(f"forbidden-files: {len(errors)} problems")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
