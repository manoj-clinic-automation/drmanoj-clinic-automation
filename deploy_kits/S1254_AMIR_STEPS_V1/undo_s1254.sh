#!/bin/bash
# undo_s1254.sh -- puts amir_day.py (eb0984f0), expiry_watch.py (87fe4b70) and stock_amir.html (72034c2e) back from their backups, then
# restarts clinic-finance. The table s1254_fix_tap stays (unread). S1253 is not touched (its own undo).
set -u; ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; ok=1
for p in amir_day.py:eb0984f0 expiry_watch.py:87fe4b70 stock_amir.html:72034c2e; do f="${p%%:*}"; h="${p##*:}"; B="$ROOT/finance/$f.bak_S1254_$h"
  if [ -s "$B" ]; then \cp -p "$B" "$ROOT/finance/$f" && echo "$f put back at $(md5sum "$ROOT/finance/$f" | cut -c1-8)"; else echo "!! no backup $B"; ok=0; fi
done
[ "${NORESTART:-0}" = 1 ] || { "$SYSTEMCTL" restart clinic-finance && echo "clinic-finance restarted"; }
[ "$ok" = 1 ]
