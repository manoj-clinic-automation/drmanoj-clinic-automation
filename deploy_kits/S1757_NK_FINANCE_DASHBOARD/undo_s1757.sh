#!/bin/bash
# undo_s1757.sh -- S1757_NK_FINANCE_DASHBOARD back out: the two files from their backups, the dashboard's own file away, clinic-finance restarted. No data to put back.
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
for p in finance/lab_month.py:3c46fdc0 finance/lab_owner.py:b552f431; do
  f=${p%%:*}; B="$ROOT/$f.bak_S1757_${p##*:}"
  [ -s "$B" ] && \cp -p "$B" "$ROOT/$f" && echo "$f restored ($(md5sum "$ROOT/$f" | cut -c1-8))"; done
rm -f "$ROOT/finance/lab_dashboard.py" && echo "finance/lab_dashboard.py taken away"
[ "${NORESTART:-0}" = 1 ] || { $SYSTEMCTL restart clinic-finance && echo "clinic-finance restarted"; }
