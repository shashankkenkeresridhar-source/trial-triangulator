# Source this at the start of EVERY Data Lab session (the home folder is wiped on each server restart;
# only ~/vault persists):
#
#     source ~/vault/trial-triangulator/scripts/datalab_env.sh
#
# It points every cache and tool at ~/vault, re-creates the per-session git settings and activates the venv.

export VAULT="$HOME/vault"
export REPO="$VAULT/trial-triangulator"

# Python / package caches that must survive restarts
export UV_INSTALL_DIR="$VAULT/.uv/bin"            # where the uv binary lives
export UV_PYTHON_INSTALL_DIR="$VAULT/.uv/python"  # uv-managed Python 3.11 (the .venv links to it)
export UV_CACHE_DIR="$VAULT/.uv/cache"
export HF_HOME="$VAULT/.hf"                       # Hugging Face models (embeddings, NLI, DistilBERT, Qwen)
export PIP_CACHE_DIR="$VAULT/.pip-cache"
export PATH="$UV_INSTALL_DIR:$PATH"

# git: the global config (~/.gitconfig) is wiped on restart, and the new container user makes git
# distrust the folder ("dubious ownership"), so these two lines are needed every session.
git config --global --add safe.directory "$REPO" 2>/dev/null
git config --global user.name  >/dev/null || echo "Tip: set git user.name / user.email in the repo: git config user.name '...'"
# The token is stored INSIDE the vault (repo-local setting, survives restarts), never in the repository itself.
git -C "$REPO" config credential.helper "store --file=$VAULT/.git-credentials"

if [ -f "$REPO/.venv/bin/activate" ]; then
    # shellcheck disable=SC1091
    source "$REPO/.venv/bin/activate"
    cd "$REPO" || true
    echo "Data Lab env ready: $(python --version), HF_HOME=$HF_HOME"
else
    echo "No .venv yet: run  bash scripts/setup_datalab.sh  first"
fi
