#!/usr/bin/env bash
# One command: ./run.sh  -> http://127.0.0.1:8787 (offline demo unless AWS creds + NAPKIN_BUCKET are set)
set -e
cd "$(dirname "$0")"
[ -d .venv ] || python3 -m venv .venv
.venv/bin/pip install -q -r requirements.txt
exec .venv/bin/python server.py
