#!/bin/bash
# undo_s1413.sh -- S1413_RETURNS_NOT_BILLS back out: the nine files from their backups. No table or setting was made; an alert it closed stays closed.
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
for p in "porders.py:16724d24" "porders_s454.py:5c9752aa" "order_sheet.py:d53a9b2a" "order_due_book.py:cac1aeeb" "purchase_app.py:2d386153" "scan_register.py:ff6cb77a" "marg_billwatch.py:bd806915" "pharm_alert.py:fc18b7fe" "strength_check.py:587b8bd8"; do f=${p%%:*}; h=${p##*:}; B="$ROOT/finance/$f.bak_S1413_$h"
  [ -s "$B" ] && \cp -p "$B" "$ROOT/finance/$f" && echo "$f restored ($(md5sum "$ROOT/finance/$f" | cut -c1-8))"; done
[ "${NORESTART:-0}" = 1 ] || { $SYSTEMCTL restart clinic-finance && echo "clinic-finance restarted"; }
