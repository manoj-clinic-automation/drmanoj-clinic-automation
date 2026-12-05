#!/bin/bash
# undo_s1095.sh -- puts back every row kit S1095 changed, from /root/finance/logs/s1095_before.json.
set -u; KDIR="$(cd "$(dirname "$0")" && pwd)"; VPY="${VPY:-/root/wa/venv/bin/python3}"; ROOT="${ROOT:-/root}"; DB="${LIVE_DB:-$ROOT/finance/finance.db}"
(cd /tmp && FINANCE_DB="$DB" PYTHONDONTWRITEBYTECODE=1 "$VPY" -W ignore -B "$KDIR/relink_s1095.py" "$ROOT/finance" "$DB" undo "$ROOT/finance/logs" 2>&1 | tail -1)
