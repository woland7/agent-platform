#!/bin/sh
set -eu

SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
BACKEND_DIR=$(CDPATH= cd -- "$SCRIPT_DIR/.." && pwd)

BROKEN_VENV="$BACKEND_DIR/.venv"
LOCAL_VENV="$BACKEND_DIR/.venv-local"

if [ -e "$BROKEN_VENV" ] && [ ! -w "$BROKEN_VENV" ]; then
  cat <<'EOF'
backend/.venv exists but is not writable by the current user.
This usually happens when it was created by a container or another user.

The repository-local workaround is backend/.venv-local.
Use backend/scripts/uv-local.sh for uv commands.
EOF
fi

export UV_PROJECT_ENVIRONMENT=.venv-local
cd "$BACKEND_DIR"
exec uv sync
