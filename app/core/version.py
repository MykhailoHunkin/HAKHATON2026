import os
import subprocess


def current_sha() -> str:
    for env in ("GITHUB_SHA", "DEPLOY_SHA", "GIT_SHA"):
        value = os.getenv(env)
        if value:
            return value[:12]
    try:
        return (
            subprocess.check_output(
                ["git", "rev-parse", "--short=12", "HEAD"],
                stderr=subprocess.DEVNULL,
                timeout=3,
            )
            .decode()
            .strip()
        )
    except (OSError, subprocess.SubprocessError):
        return "unknown"
