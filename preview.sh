#!/bin/bash
set -euo pipefail

cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"

if [[ ! -x .venv/bin/python ]]; then
    python3 -m venv .venv
fi
if ! .venv/bin/python -c 'import zensical, jinja2, tomli_w' 2>/dev/null; then
    echo "[Docs] Installing preview dependencies…"
    .venv/bin/python -m pip install -r requirements-docs.txt
fi
exec .venv/bin/python preview.py
