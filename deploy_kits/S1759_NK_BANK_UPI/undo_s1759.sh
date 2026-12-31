#!/bin/bash
# undo_s1759.sh -- S1759_NK_BANK_UPI back out: the three files from their backups, lab_bankupi.py away, clinic-finance restarted.
# The table lab_bank_day (day totals only) stays in finance.db: nothing reads it once the files are back, and a second install finds it as it is.
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
for p in finance/lab_month.py:0f05408a finance/lab_dashboard.py:bea03340 finance/lab_journey_web.py:54da6f2d; do
  f=${p%%:*}; B="$ROOT/$f.bak_S1759_${p##*:}"
  [ -s "$B" ] && \cp -p "$B" "$ROOT/$f" && echo "$f restored ($(md5sum "$ROOT/$f" | cut -c1-8))"; done
rm -f "$ROOT/finance/lab_bankupi.py" && echo "finance/lab_bankupi.py taken away"
[ "${NORESTART:-0}" = 1 ] || { $SYSTEMCTL restart clinic-finance && echo "clinic-finance restarted"; }
