#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
for py in python3.13 python3.14 python3.12 python3.11 python3; do
  if command -v "$py" >/dev/null 2>&1 && "$py" -c 'import sys; sys.exit(0 if (3,11) <= sys.version_info[:2] <= (3,14) and sys.maxsize > 2**32 else 1)'; then
    exec "$py" setup_env.py "$@"
  fi
done
printf '%s\n' 'Install 64-bit Python 3.13 or 3.14 (with venv support).' >&2
exit 1
