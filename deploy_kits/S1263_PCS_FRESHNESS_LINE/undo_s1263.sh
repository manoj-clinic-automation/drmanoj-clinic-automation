#!/bin/bash
# undo_s1263.sh -- puts pc_kits.py back to dcbc2f1c from its backup and restarts clinic-finance (unless NORESTART=1).
set -u
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
B="$ROOT/finance/pc_kits.py.bak_S1263_dcbc2f1c"
[ -s "$B" ] || { echo "no backup $B - nothing undone"; exit 1; }
\cp -p "$B" "$ROOT/finance/pc_kits.py" && echo "pc_kits.py back to $(md5sum "$ROOT/finance/pc_kits.py" | cut -c1-8)"
[ "${NORESTART:-0}" = 1 ] || "$SYSTEMCTL" restart clinic-finance
echo "S1263 undone $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST')"
