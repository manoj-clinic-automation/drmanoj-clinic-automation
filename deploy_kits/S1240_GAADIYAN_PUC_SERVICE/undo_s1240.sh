#!/bin/bash
# undo_s1240.sh -- puts month_jobs.py back at 7e5295bc (S1239) from its backup, then restarts clinic-finance. The table mj_gaadi_done, if made, stays (unread); the Renewals rows renewed meanwhile stay renewed.
set -u; ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
B="$ROOT/finance/month_jobs.py.bak_S1240_7e5295bc"
[ -s "$B" ] || { echo "!! no backup $B"; exit 1; }
\cp -p "$B" "$ROOT/finance/month_jobs.py" && echo "month_jobs.py put back at $(md5sum "$ROOT/finance/month_jobs.py" | cut -c1-8)"
[ "${NORESTART:-0}" = 1 ] || { "$SYSTEMCTL" restart clinic-finance && echo "clinic-finance restarted"; }
