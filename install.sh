#!/usr/bin/env bash
# Install into a dedicated Linux directory, keep the host's CUDA-enabled torch.
set -euo pipefail
cd "$(dirname "$0")"
PY="${PYTHON:-python3}"
export MAGI_ROOT="${MAGI_ROOT:-/root/magi-video-runtime}"
COMFY="$MAGI_ROOT/ComfyUI"
NODES="$COMFY/custom_nodes/ComfyUI-MAGI2-Mamad"
VENV="$MAGI_ROOT/venv"

test "$(uname -s)" = Linux || { echo '需要 AutoDL / Linux x86_64 的 NVIDIA 环境。 / Use Linux x86_64 with NVIDIA CUDA.'; exit 1; }
command -v git >/dev/null
"$PY" - <<'PY'
import platform, sys
if platform.machine() != "x86_64" or not (3, 11) <= sys.version_info[:2] <= (3, 13):
    sys.exit("建议 x86_64 + Python 3.12，支持 Python 3.11 至 3.13。 / Use x86_64 with Python 3.11–3.13. We recommend 3.12.")
import torch
if not torch.version.cuda or tuple(map(int,torch.version.cuda.split(".")[:2])) < (12,8) or tuple(map(int,torch.__version__.split(".")[:2])) < (2,8):
    sys.exit("请用预装 CUDA >= 12.8 且 PyTorch >= 2.8 的基础镜像。 / Use a base image with PyTorch 2.8+ built for CUDA 12.8+.")
print("PyTorch", torch.__version__, "CUDA", torch.version.cuda)
PY

mkdir -p "$MAGI_ROOT"
checkout_fixed() {
    local url="$1" rev="$2" dst="$3" tmp
    if [[ -d "$dst/.git" ]]; then
        if [[ "$(git -C "$dst" rev-parse HEAD)" != "$rev" ]] ||
           [[ -n "$(git -C "$dst" status --porcelain --untracked-files=no)" ]]; then
            echo "保留现有目录，版本或本地修改不匹配：$dst。请改用新的 MAGI_ROOT。 / Revision mismatch or local changes. Choose a new MAGI_ROOT." >&2
            exit 1
        fi
        return
    fi
    if [[ -e "$dst" || -L "$dst" ]]; then echo "目标已存在，未覆盖：$dst / Destination already exists."; exit 1; fi
    mkdir -p "$(dirname "$dst")"
    tmp="$(mktemp -d "$dst.tmp.XXXXXX")"
    git -C "$tmp" init -q
    git -C "$tmp" remote add origin "$url"
    git -C "$tmp" fetch --depth=1 origin "$rev"
    git -C "$tmp" checkout -q --detach FETCH_HEAD
    test "$(git -C "$tmp" rev-parse HEAD)" = "$rev"
    mv "$tmp" "$dst"
}

checkout_fixed https://github.com/Comfy-Org/ComfyUI.git 908b255d84823bcd8449ce149bdd1ef3706a6490 "$COMFY"
checkout_fixed https://github.com/mamad8c/ComfyUI-MAGI2-Mamad.git 033c5b4d2a3d5825029f5384ae1b9203c663b3fe "$NODES"

if [[ ! -x "$VENV/bin/python" ]]; then
    "$PY" -m venv --system-site-packages "$VENV"
fi
"$VENV/bin/python" - <<'PY' > "$MAGI_ROOT/torch-constraints.txt"
import importlib.metadata as md
for name in ("torch", "torchvision", "torchaudio", "triton"):
    try:
        print(f"{name}=={md.version(name)}")
    except md.PackageNotFoundError:
        pass
PY
"$VENV/bin/python" -m pip install --no-cache-dir -c "$MAGI_ROOT/torch-constraints.txt" \
   -r "$COMFY/requirements.txt" 'huggingface_hub>=0.34' 'aiohttp>=3.11.8,<4'
"$VENV/bin/python" -B - <<'PY'
import aiohttp, av, torch, torchvision, PIL, huggingface_hub
from deploy import NODE, STACK
from pipeline import validate
validate(NODE)
print("已验证上游的 3 个视频工作流，版本目录 / All three graph structures passed validation.", STACK)
PY
"$VENV/bin/python" -m pip list --format=freeze --disable-pip-version-check > "$MAGI_ROOT/environment.txt"
"$VENV/bin/python" -B deploy.py plan
echo '安装完成，尚未下载权重。先检查 plan 清单，再执行 bash start.sh。 / Setup complete. No weights downloaded. Review the plan before running bash start.sh.'
