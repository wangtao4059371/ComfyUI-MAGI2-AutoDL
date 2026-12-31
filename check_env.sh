#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
PY="${MAGI_ROOT:-/root/magi-video-runtime}/venv/bin/python"
if [[ "${1:-}" == "--offline" ]]; then
    python3 -B deploy.py plan
    exec python3 -B -m unittest -v test_video
fi
if [[ ! -x "$PY" ]]; then echo '未安装。仅校验仓库请用 bash check_env.sh --offline'; exit 1; fi
exec "$PY" -B deploy.py doctor "$@"
