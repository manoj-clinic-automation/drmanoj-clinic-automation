#!/bin/bash
# undo_s1663.sh -- S1663_SANJ_ONCE_DOORS back out: the six files from their backups (the live files of 26-Dec), clinic-finance restarted.
# The doors then take saves without the once-only key, exactly as before. Keys already kept in save_once.db stay (the parent's store; purged by age).
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
for p in hub_cash.py:8d6c3f69 darpan_kal.py:caccf758 darpan_app.py:1a7c76a0 stock_app.py:49687127 purchase_app.py:61607999 returns_desk.py:93fd7556; do
  f=${p%%:*}; B="$ROOT/finance/$f.bak_S1663_${p##*:}"
  [ -s "$B" ] && \cp -p "$B" "$ROOT/finance/$f" && echo "$f restored ($(md5sum "$ROOT/finance/$f" | cut -c1-8))"
done
[ "${NORESTART:-0}" = 1 ] || { $SYSTEMCTL restart clinic-finance && echo "clinic-finance restarted"; }
