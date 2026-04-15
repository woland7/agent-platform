#!/bin/sh
set -eu

SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
BACKEND_DIR=$(CDPATH= cd -- "$SCRIPT_DIR/.." && pwd)

export UV_PROJECT_ENVIRONMENT=.venv-local

cd "$BACKEND_DIR"
exec uv "$@"
