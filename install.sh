#!/usr/bin/env bash
set -euo pipefail

APP_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"

if ! command -v python3 >/dev/null 2>&1; then
  echo "Error: python3 is not installed or not on PATH." >&2
  exit 1
fi

if ! command -v rtl_433 >/dev/null 2>&1; then
  echo "Error: rtl_433 is not installed or not on PATH." >&2
  echo "Install rtl_433 using the instructions for your Linux distribution, then run this script again." >&2
  exit 1
fi

mkdir -p "$HOME/rfbase/captures"
chmod +x "$APP_DIR/rfbase.py"

printf '\nRFbase prerequisites look present.\n'
printf 'Application: %s/rfbase.py\n' "$APP_DIR"
printf 'Data directory: %s/rfbase\n' "$HOME"
printf '\nStart RFbase with:\n  python3 "%s/rfbase.py"\n' "$APP_DIR"
printf '\nThen open http://127.0.0.1:8433 in a browser on this computer.\n'
printf 'URH is optional and must be installed separately for the Open in URH feature.\n'
