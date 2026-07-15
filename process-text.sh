#!/usr/bin/env bash
# Thin wrapper so the old ./process-text.sh muscle memory still works.
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec python3 "$SCRIPT_DIR/xls_remaker.py" "$@"
