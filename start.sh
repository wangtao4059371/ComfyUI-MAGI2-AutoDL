#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
umask 077
PY="${MAGI_ROOT:-/root/magi-video-runtime}/venv/bin/python"
if [[ ! -x "$PY" ]]; then echo '请先执行 bash install.sh / Run bash install.sh first.'; exit 1; fi
export PYTHONUNBUFFERED=1
exec "$PY" -B deploy.py start "$@"
