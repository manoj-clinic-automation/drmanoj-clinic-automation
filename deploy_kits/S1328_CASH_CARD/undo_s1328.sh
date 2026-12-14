#!/bin/bash
# undo_s1328.sh -- S1328_CASH_CARD back out: darpan_kal.py and darpan_kal.html from their backups; the two new card files moved aside
# (renamed .undone_S1328). The asks table darpan_kal_s1328_ask stays (read by nothing once the old files are back).
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
for p in "darpan_kal.py:fbe031bd" "darpan_kal.html:01698fe2"; do f=${p%%:*}; h=${p##*:}; B="$ROOT/finance/$f.bak_S1328_$h"
  [ -s "$B" ] && \cp -p "$B" "$ROOT/finance/$f" && echo "$f restored ($(md5sum "$ROOT/finance/$f" | cut -c1-8))"; done
for f in darpan_cash_card.js darpan_cash_card.html; do [ -e "$ROOT/finance/$f" ] && mv -f "$ROOT/finance/$f" "$ROOT/finance/$f.undone_S1328" && echo "$f moved aside"; done
[ "${NORESTART:-0}" = 1 ] || { $SYSTEMCTL restart clinic-finance && echo "clinic-finance restarted"; }
