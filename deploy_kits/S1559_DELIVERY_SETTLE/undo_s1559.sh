#!/bin/bash
# undo_s1559.sh -- S1559_DELIVERY_SETTLE back out: the six files from their backups (S1179's short re-order, S1505's card, the old words as
# before). The table order_short_settle and the settings settle.on / settle.since stay; nothing reads them without this kit.
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
for p in order_short.py:e996662a look_first.py:0a819661 darpan_kal.html:79bacdcd order_sheet.py:f3756258 porders_s454.py:a2a8e715 owner_book.py:7671f75b; do
  f=${p%%:*}; h=${p##*:}; B="$ROOT/finance/$f.bak_S1559_$h"
  [ -s "$B" ] && \cp -p "$B" "$ROOT/finance/$f" && echo "$f restored ($(md5sum "$ROOT/finance/$f" | cut -c1-8))"
done
[ "${NORESTART:-0}" = 1 ] || { $SYSTEMCTL restart clinic-finance && echo "clinic-finance restarted"; }
