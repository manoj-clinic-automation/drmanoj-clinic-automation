#!/bin/bash
# undo_s1525.sh -- S1525_PAY_STEPS back out: purchase_app.py and sanjeevni_approvals.py from their backups. The pay page, its doors and
# Needs you as before; a NEFT event the look-back wrote stays (it is the usual provisional row, OK / Not this in Needs you).
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
for p in purchase_app.py:430f10e0 sanjeevni_approvals.py:f5cb662d; do f=${p%%:*}; h=${p##*:}; B="$ROOT/finance/$f.bak_S1525_$h"
  [ -s "$B" ] && \cp -p "$B" "$ROOT/finance/$f" && echo "$f restored ($(md5sum "$ROOT/finance/$f" | cut -c1-8))"; done
[ "${NORESTART:-0}" = 1 ] || { $SYSTEMCTL restart clinic-finance && echo "clinic-finance restarted"; }
