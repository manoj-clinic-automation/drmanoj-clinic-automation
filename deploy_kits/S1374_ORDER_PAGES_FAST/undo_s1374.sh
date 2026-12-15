#!/bin/bash
# undo_s1374.sh -- S1374_ORDER_PAGES_FAST back out: the five files from their backups. No table was made.
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
for p in "porders.py:86bf84c0" "record_judges.py:ec037f18" "stock_figure.py:e3a4fde4" "stock_watch.py:9c1a2b26" "darpan_book.py:5aa54716"; do f=${p%%:*}; h=${p##*:}; B="$ROOT/finance/$f.bak_S1374_$h"
  [ -s "$B" ] && \cp -p "$B" "$ROOT/finance/$f" && echo "$f restored ($(md5sum "$ROOT/finance/$f" | cut -c1-8))"; done
[ "${NORESTART:-0}" = 1 ] || { $SYSTEMCTL restart clinic-finance && echo "clinic-finance restarted"; }
