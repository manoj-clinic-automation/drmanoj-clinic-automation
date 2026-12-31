#!/bin/bash
# undo_s1760.sh -- S1760_NK_DTH_MONEY back out: the two files from their backups, lab_dthmoney.py away, clinic-finance restarted.
# The tables lab_dth_month and lab_dth_month_log (what he gave) stay in lab.db: nothing reads them once the files are back.
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
for p in finance/lab_month.py:292d15f4 finance/lab_dashboard.py:5fb88e21; do
  f=${p%%:*}; B="$ROOT/$f.bak_S1760_${p##*:}"
  [ -s "$B" ] && \cp -p "$B" "$ROOT/$f" && echo "$f restored ($(md5sum "$ROOT/$f" | cut -c1-8))"; done
rm -f "$ROOT/finance/lab_dthmoney.py" && echo "finance/lab_dthmoney.py taken away"
[ "${NORESTART:-0}" = 1 ] || { $SYSTEMCTL restart clinic-finance && echo "clinic-finance restarted"; }
