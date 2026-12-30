#!/bin/bash
# undo_s1744.sh -- S1744_SHARED_STAFF_PAY back out: both files from their backups, both services restarted. The table salary_shared stays, read by nothing then;
# Pravesh's row in salary_unit stays (he was the lab's). The expenses follow at the next reading (02:56, or Re-read on the page).
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
for p in finance/expense_feed.py:38c80817 staff_register/salary_door.py:8b421f7d; do
  f=${p%%:*}; B="$ROOT/$f.bak_S1744_${p##*:}"
  [ -s "$B" ] && \cp -p "$B" "$ROOT/$f" && echo "$f restored ($(md5sum "$ROOT/$f" | cut -c1-8))"; done
[ "${NORESTART:-0}" = 1 ] || { $SYSTEMCTL restart clinic-finance && $SYSTEMCTL restart staff-register && echo "clinic-finance and staff-register restarted"; }
