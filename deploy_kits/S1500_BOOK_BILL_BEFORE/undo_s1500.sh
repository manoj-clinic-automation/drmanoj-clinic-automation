#!/bin/bash
# undo_s1500.sh -- S1500_BOOK_BILL_BEFORE back out: order_book.py and data_doctor.py from their backups, the setting book.match_from it
# seeded gone, the order book built again by the old code (it is rebuilt every ten minutes anyway). Short of this: setting book.bill_before 0
# turns the new rule off without touching a file (the next build is the old book).
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; VPY="${VPY:-/root/wa/venv/bin/python3}"; LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"
for p in order_book.py:e2e25a97 data_doctor.py:6eb0e400; do f=${p%%:*}; h=${p##*:}; B="$ROOT/finance/$f.bak_S1500_$h"
  [ -s "$B" ] && \cp -p "$B" "$ROOT/finance/$f" && echo "$f restored ($(md5sum "$ROOT/finance/$f" | cut -c1-8))"; done
"$VPY" -B -c "import sqlite3,sys; c=sqlite3.connect(sys.argv[1], timeout=60); c.execute(\"DELETE FROM setting WHERE key='book.match_from' AND note LIKE 'S1500%'\"); c.commit()" "$LIVE_DB" && echo "book.match_from removed"
(cd "$ROOT/finance" && FINANCE_DB="$LIVE_DB" flock -w 120 "${BOOK_LOCK:-/tmp/order_book.lock}" "$VPY" -B order_book.py build 2>&1 | tail -1 | cut -c1-160)
[ "${NORESTART:-0}" = 1 ] || { $SYSTEMCTL restart clinic-finance && echo "clinic-finance restarted"; }
