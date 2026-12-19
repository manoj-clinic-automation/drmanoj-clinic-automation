#!/bin/bash
# undo_s1494.sh -- S1494_ORDER_WORK_LIGHTER back out: the six files from their backups, work_seen.py and its small table gone.
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; VPY="${VPY:-/root/wa/venv/bin/python3}"; LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"
for p in darpan_book.py:ab08775d med_names.py:a7439e3f shelf_figure.py:ae61397a order_sheet.py:f64d0ce0 order_flow_due.py:92195c20 order_short.py:3e7224dd; do f=${p%%:*}; h=${p##*:}; B="$ROOT/finance/$f.bak_S1494_$h"
  [ -s "$B" ] && \cp -p "$B" "$ROOT/finance/$f" && echo "$f restored ($(md5sum "$ROOT/finance/$f" | cut -c1-8))"; done
rm -f "$ROOT/finance/work_seen.py" && echo "work_seen.py gone"
"$VPY" -B -c "import sqlite3,sys; c=sqlite3.connect(sys.argv[1], timeout=60); c.execute('DROP TABLE IF EXISTS order_work_seen'); c.commit()" "$LIVE_DB"
[ "${NORESTART:-0}" = 1 ] || { $SYSTEMCTL restart clinic-finance && echo "clinic-finance restarted"; }
