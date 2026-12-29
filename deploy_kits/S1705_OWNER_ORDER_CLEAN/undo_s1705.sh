#!/bin/bash
# undo_s1705.sh -- S1705_OWNER_ORDER_CLEAN back out: order_today.py and owner_book.py from their backups (c50b2390, 6ec96e26),
# order_owner.py out, sys_preview.py back from _archive_S1705/, clinic-finance restarted.
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; F="$ROOT/finance"
for p in order_today.py:c50b2390 owner_book.py:6ec96e26; do f=${p%%:*}; B="$F/$f.bak_S1705_${p##*:}"
  [ -s "$B" ] && \cp -p "$B" "$F/$f" && echo "$f restored ($(md5sum "$F/$f" | cut -c1-8))"; done
[ -s "$F/_archive_S1705/sys_preview.py" ] && mv -f "$F/_archive_S1705/sys_preview.py" "$F/sys_preview.py" && echo "sys_preview.py back"
[ -e "$F/order_owner.py" ] && mkdir -p "$F/_archive_S1705" && mv -f "$F/order_owner.py" "$F/_archive_S1705/order_owner.py.undone" && echo "order_owner.py out"
[ "${NORESTART:-0}" = 1 ] || { $SYSTEMCTL restart clinic-finance && echo "clinic-finance restarted"; }
