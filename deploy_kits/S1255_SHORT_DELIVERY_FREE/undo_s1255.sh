#!/bin/bash
# undo_s1255.sh -- puts stock_watch.py back at 7a7e68ca from its backup, then restarts clinic-finance.
set -u; ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
B="$ROOT/finance/stock_watch.py.bak_S1255_7a7e68ca"
[ -s "$B" ] || { echo "!! no backup $B"; exit 1; }
\cp -p "$B" "$ROOT/finance/stock_watch.py" && echo "stock_watch.py put back at $(md5sum "$ROOT/finance/stock_watch.py" | cut -c1-8)"
[ "${NORESTART:-0}" = 1 ] || { "$SYSTEMCTL" restart clinic-finance && echo "clinic-finance restarted"; }
