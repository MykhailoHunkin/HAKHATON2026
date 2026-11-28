#!/bin/sh
# Копирует git-хуки проекта в .git/hooks.
set -eu

root="$(git rev-parse --show-toplevel)"
cp "$root/scripts/git/pre-push" "$root/.git/hooks/pre-push"
chmod +x "$root/.git/hooks/pre-push"
echo "installed: .git/hooks/pre-push"
