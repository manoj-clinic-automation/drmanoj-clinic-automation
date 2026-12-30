#!/bin/bash
# undo_s1745.sh -- S1745_ONE_EXPENSE_FIGURE back out: four files from their backups, clinic-finance restarted. Nothing else was written.
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
for p in finance/xray_place.py:84bea742 finance/month_read.py:d712b5e7 finance/month_page.html:06b0999b finance/group_revenue.py:4899b6da; do
  f=${p%%:*}; B="$ROOT/$f.bak_S1745_${p##*:}"
  [ -s "$B" ] && \cp -p "$B" "$ROOT/$f" && echo "$f restored ($(md5sum "$ROOT/$f" | cut -c1-8))"; done
[ "${NORESTART:-0}" = 1 ] || { $SYSTEMCTL restart clinic-finance && echo "clinic-finance restarted"; }
