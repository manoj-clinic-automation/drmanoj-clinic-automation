#!/bin/bash
# undo_s1232.sh -- S1232_UNKNOWN_ID_HOLD taken back: /root/finance/finance_ingest.py back to e5853428 from its backup, clinic-finance
# restarted. The kit wrote no table and no setting; questions it opened (identity_dispute rows) stay for a person.
# Lighter: setting ingest.unknown_id_hold = 0 turns the guard off without a file change.
set -u
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
B="$ROOT/finance/finance_ingest.py.bak_S1232_e5853428"
[ -f "$B" ] && \cp -p "$B" "$ROOT/finance/finance_ingest.py" && echo "finance_ingest.py back at $(md5sum "$ROOT/finance/finance_ingest.py" | cut -c1-8)"
[ "${NORESTART:-0}" = 1 ] || { "$SYSTEMCTL" restart clinic-finance && echo "clinic-finance restarted"; }
echo "S1232 undone $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST')"
