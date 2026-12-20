#!/bin/bash
# undo_s1512.sh -- S1512_REPORTS_LINK_SHARE back out: marg_flows.py and owner_console.py from their backups. The lists and the console as before.
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
for p in marg_flows.py:cc68a1af owner_console.py:1c5be371; do f=${p%%:*}; h=${p##*:}; B="$ROOT/finance/$f.bak_S1512_$h"
  [ -s "$B" ] && \cp -p "$B" "$ROOT/finance/$f" && echo "$f restored ($(md5sum "$ROOT/finance/$f" | cut -c1-8))"; done
[ "${NORESTART:-0}" = 1 ] || { $SYSTEMCTL restart clinic-finance && echo "clinic-finance restarted"; }
