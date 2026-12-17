#!/bin/bash
# undo_s1434.sh -- S1434_PURCHASE_IN_NOTICE back out: the two files from their backups. No table or setting was made.
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
for p in "owner_notice.py:117b04fc" "marg_hand_change.py:8f3c268a"; do f=${p%%:*}; h=${p##*:}; B="$ROOT/finance/$f.bak_S1434_$h"
  [ -s "$B" ] && \cp -p "$B" "$ROOT/finance/$f" && echo "$f restored ($(md5sum "$ROOT/finance/$f" | cut -c1-8))"; done
[ "${NORESTART:-0}" = 1 ] || { $SYSTEMCTL restart clinic-finance && echo "clinic-finance restarted"; }
