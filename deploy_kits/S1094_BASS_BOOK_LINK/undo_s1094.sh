#!/bin/bash
# undo_s1094.sh -- removes only the two link rows this kit wrote (who = the kit).
set -u; KDIR="$(cd "$(dirname "$0")" && pwd)"; VPY="${VPY:-/root/wa/venv/bin/python3}"; ROOT="${ROOT:-/root}"; DB="${LIVE_DB:-$ROOT/finance/finance.db}"
(cd /tmp && PYTHONDONTWRITEBYTECODE=1 "$VPY" -W ignore -B "$KDIR/link_s1094.py" "$ROOT/finance" "$DB" undo 2>&1 | tail -1)
