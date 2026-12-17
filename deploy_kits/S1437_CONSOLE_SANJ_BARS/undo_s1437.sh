#!/bin/bash
# undo_s1437.sh -- S1437_CONSOLE_SANJ_BARS back out: the two files from their backups. No table or setting was made.
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
for p in "owner_console.py:0cd273ed" "owner_console.html:af971de4"; do f=${p%%:*}; h=${p##*:}; B="$ROOT/finance/$f.bak_S1437_$h"
  [ -s "$B" ] && \cp -p "$B" "$ROOT/finance/$f" && echo "$f restored ($(md5sum "$ROOT/finance/$f" | cut -c1-8))"; done
[ "${NORESTART:-0}" = 1 ] || { $SYSTEMCTL restart clinic-finance && echo "clinic-finance restarted"; }
