#!/bin/bash
# undo_s1713.sh -- S1713_REVENUE_TODAY_AND_LINK back out: clinic_revenue.py (d3bfb84e, S1712's) and month_read.py (ec464ce9) from their backups,
# clinic-finance restarted. Nothing in finance.db was changed by this kit.
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
for p in clinic_revenue.py:d3bfb84e month_read.py:ec464ce9; do f=${p%%:*}; B="$ROOT/finance/$f.bak_S1713_${p##*:}"
  [ -s "$B" ] && \cp -p "$B" "$ROOT/finance/$f" && echo "$f restored ($(md5sum "$ROOT/finance/$f" | cut -c1-8))"; done
[ "${NORESTART:-0}" = 1 ] || { $SYSTEMCTL restart clinic-finance && echo "clinic-finance restarted"; }
