#!/usr/bin/env bash
# =====================================================================
# One-command setup for the Data Lab server (Linux, JupyterHub, no root needed).
# Run from the repo root:   bash scripts/setup_datalab.sh
#
# What it does, step by step:
#   1. Prints system info (OS, CPU, RAM, disk, GPU) and checks that the data sources are reachable
#   2. Installs uv (a fast Python package manager) into ~/vault/.uv/bin if missing (home is wiped on restart)
#   3. Creates .venv in the repo with Python 3.11 managed by uv (independent of the image's Python),
#      so the SAME environment works on both images (GPU "PyTorch (LLM Focus)" and CPU "Data Analysis")
#   4. Installs the PyTorch build that matches the NVIDIA driver (CUDA) or the CPU build if there is no GPU.
#      A CUDA build still runs on a CPU-only node, so run this script ONCE on the GPU image.
#   5. Installs the pinned project dependencies (requirements-linux.txt)
#   6. Saves the exact installed versions to results/env_freeze_linux.txt (reproducibility)
#
# Safe to re-run: it skips steps that are already done.
# =====================================================================
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"
# Everything that must survive a server restart lives in ~/vault (the home folder is wiped on restart).
VAULT="${VAULT:-$HOME/vault}"
export UV_INSTALL_DIR="${UV_INSTALL_DIR:-$VAULT/.uv/bin}"
export UV_PYTHON_INSTALL_DIR="${UV_PYTHON_INSTALL_DIR:-$VAULT/.uv/python}"
export UV_CACHE_DIR="${UV_CACHE_DIR:-$VAULT/.uv/cache}"
export HF_HOME="${HF_HOME:-$VAULT/.hf}"
export PATH="$UV_INSTALL_DIR:$PATH"

section() { printf '\n===== %s =====\n' "$1"; }

# ---------------------------------------------------------------------
section "1. System info"
echo "OS:      $(uname -sr)"
echo "CPU:     $(lscpu 2>/dev/null | awk -F: '/Model name/ {gsub(/^ +/, "", $2); print $2; exit}') ($(nproc) cores)"
echo "RAM:     $(free -g | awk '/Mem:/ {print $2 " GB total, " $7 " GB available"}')"
echo "Disk:    $(df -h "$HOME" | awk 'NR==2 {print $4 " free in $HOME"}')"
echo "Python:  $(python3 --version 2>&1 || echo 'none')"
echo "tmux:    $(command -v tmux || echo 'not installed')"

CUDA_DRIVER_VERSION=""
if command -v nvidia-smi >/dev/null 2>&1 && nvidia-smi >/dev/null 2>&1; then
    nvidia-smi --query-gpu=name,memory.total,memory.used,driver_version --format=csv,noheader | sed 's/^/GPU:     /'
    # "CUDA Version: 12.4" in the nvidia-smi header = the newest CUDA the driver supports
    CUDA_DRIVER_VERSION="$(nvidia-smi | grep -oE 'CUDA Version: [0-9]+\.[0-9]+' | awk '{print $3}' || true)"
    echo "Driver supports CUDA up to: ${CUDA_DRIVER_VERSION:-unknown}"
else
    echo "GPU:     none detected (CPU image)"
fi

# ---------------------------------------------------------------------
section "1b. Network check (000 = not reachable)"
for url in \
    https://clinicaltrials.gov/api/v2/version \
    https://eutils.ncbi.nlm.nih.gov/entrez/eutils/einfo.fcgi \
    "https://api.fda.gov/drug/drugsfda.json?limit=1" \
    https://www.accessdata.fda.gov/scripts/cder/daf/ \
    https://huggingface.co \
    https://api.anthropic.com \
    https://github.com \
    https://download.pytorch.org/whl/ ; do
    code="$(curl -s -o /dev/null -m 20 -w '%{http_code}' "$url" || true)"
    printf '%-60s %s\n' "$url" "$code"
done

# ---------------------------------------------------------------------
section "2. uv"
if ! command -v uv >/dev/null 2>&1; then
    curl -LsSf https://astral.sh/uv/install.sh | env UV_INSTALL_DIR="$UV_INSTALL_DIR" INSTALLER_NO_MODIFY_PATH=1 sh
fi
uv --version

# ---------------------------------------------------------------------
section "3. Python 3.11 venv (.venv)"
if [ ! -x .venv/bin/python ]; then
    uv python install 3.11
    uv venv .venv --python 3.11
fi
.venv/bin/python --version

# ---------------------------------------------------------------------
section "4. PyTorch"
# Pick the PyTorch wheel index that the driver supports (newest first). No GPU -> CPU build.
pick_torch_index() {
    local v="$1"
    if [ -z "$v" ]; then echo "cpu"; return; fi
    local major="${v%%.*}" minor="${v#*.}"
    local n=$((major * 100 + minor))
    if   [ "$n" -ge 1208 ]; then echo "cu128"
    elif [ "$n" -ge 1206 ]; then echo "cu126"
    elif [ "$n" -ge 1204 ]; then echo "cu124"
    elif [ "$n" -ge 1201 ]; then echo "cu121"
    elif [ "$n" -ge 1108 ]; then echo "cu118"
    else echo "cpu"; fi
}

if .venv/bin/python -c "import torch" >/dev/null 2>&1; then
    echo "torch already installed: $(.venv/bin/python -c 'import torch; print(torch.__version__)')"
else
    TORCH_INDEX="$(pick_torch_index "$CUDA_DRIVER_VERSION")"
    echo "Installing torch from https://download.pytorch.org/whl/${TORCH_INDEX}"
    if ! uv pip install --python .venv/bin/python torch --index-url "https://download.pytorch.org/whl/${TORCH_INDEX}"; then
        echo "CUDA build failed; falling back to the CPU build"
        uv pip install --python .venv/bin/python torch --index-url https://download.pytorch.org/whl/cpu
    fi
fi
.venv/bin/python - <<'PY'
import torch
print("torch", torch.__version__, "| CUDA available:", torch.cuda.is_available())
if torch.cuda.is_available():
    print("device:", torch.cuda.get_device_name(0))
PY

# ---------------------------------------------------------------------
section "5. Project dependencies (requirements-linux.txt)"
uv pip install --python .venv/bin/python -r requirements-linux.txt
# Some libraries can force a different torch version; confirm the GPU build survived.
.venv/bin/python -c "import torch; print('after deps: torch', torch.__version__, '| CUDA available:', torch.cuda.is_available())"

# ---------------------------------------------------------------------
section "6. Freeze installed versions"
mkdir -p results
uv pip freeze --python .venv/bin/python > results/env_freeze_linux.txt
echo "saved results/env_freeze_linux.txt ($(wc -l < results/env_freeze_linux.txt) packages)"

section "DONE"
echo "Next (and at the start of every session):  source scripts/datalab_env.sh && python -m scripts.check_env"
