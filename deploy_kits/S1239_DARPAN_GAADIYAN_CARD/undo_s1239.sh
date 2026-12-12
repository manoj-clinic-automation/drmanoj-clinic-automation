#!/bin/bash
# undo_s1239.sh -- puts month_jobs.py back at 77a1b16d from its backup, then restarts clinic-finance. The table mj_gaadi_issue, if made, stays (unread).
set -u; ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
B="$ROOT/finance/month_jobs.py.bak_S1239_77a1b16d"
[ -s "$B" ] || { echo "!! no backup $B"; exit 1; }
\cp -p "$B" "$ROOT/finance/month_jobs.py" && echo "month_jobs.py put back at $(md5sum "$ROOT/finance/month_jobs.py" | cut -c1-8)"
[ "${NORESTART:-0}" = 1 ] || { "$SYSTEMCTL" restart clinic-finance && echo "clinic-finance restarted"; }
