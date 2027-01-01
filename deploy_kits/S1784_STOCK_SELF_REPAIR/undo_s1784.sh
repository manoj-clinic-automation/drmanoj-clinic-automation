#!/bin/bash
# undo_s1784.sh -- S1784_STOCK_SELF_REPAIR taken back: the two files from their backups, stock_ask.py moved aside. No table, no crontab line, no restart.
set -u
ROOT="${ROOT:-/root}"
for x in finance/spine/spine_build.py:dbc499c3 finance/doctor_core.py:33e13c91; do f="${x%%:*}"; p="${x##*:}"
  b="$ROOT/$f.bak_S1784_$p"; [ -f "$b" ] && \cp -p "$b" "$ROOT/$f"; echo "$f at $(md5sum "$ROOT/$f" | cut -c1-8)"; done
[ -f "$ROOT/finance/stock_ask.py" ] && mv -f "$ROOT/finance/stock_ask.py" "$ROOT/finance/stock_ask.py.removed_S1784" && echo "stock_ask.py moved aside"
echo "S1784 undone $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST')"
