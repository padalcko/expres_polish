#!/bin/sh
set -eu

cd "$(dirname "$0")/.."

run() {
  printf '+ %s\n' "$*"
  "$@"
}

run python3 scripts/build-site.py --check
run python3 scripts/check-ai-search.py
run python3 scripts/check-blog.py
run python3 scripts/sync-social-menu.py --check
