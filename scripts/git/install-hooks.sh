#!/bin/sh
# Enables the project git hooks via core.hooksPath (no copying into .git/hooks).
set -eu

root="$(git rev-parse --show-toplevel)"
cd "$root"
chmod +x scripts/git/pre-push 2>/dev/null || true
git config core.hooksPath scripts/git
echo "installed: core.hooksPath=$(git config --get core.hooksPath)"
