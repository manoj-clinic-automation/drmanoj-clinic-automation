#!/bin/bash
# undo_s1501.sh -- S1501_BOOK_WRITES back out: the switch off, every line the book wrote put back as it was (while the new file is still in
# place), then order_book.py and porders.py from their backups. The old writers write again from the next page read.
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; VPY="${VPY:-/root/wa/venv/bin/python3}"; LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"
(cd "$ROOT/finance" && FINANCE_DB="$LIVE_DB" "$VPY" -B -c "
import sqlite3, sys
c = sqlite3.connect(sys.argv[1], timeout=60)
c.execute(\"UPDATE setting SET value='0' WHERE key='book.writers_off'\"); c.commit()
if c.execute(\"SELECT 1 FROM sqlite_master WHERE name='order_book_write'\").fetchone():
    import order_book as OB
    d, s = OB.undo_writes_s1501(c); print('the book wrote %d line(s): put back; %d changed since, left as they are' % (d, len(s)))
" "$LIVE_DB" 2>&1 | grep -v '^S1\|mounted' | tail -2)
for p in order_book.py:f4359b1e porders.py:a85b0666; do f=${p%%:*}; h=${p##*:}; B="$ROOT/finance/$f.bak_S1501_$h"
  [ -s "$B" ] && \cp -p "$B" "$ROOT/finance/$f" && echo "$f restored ($(md5sum "$ROOT/finance/$f" | cut -c1-8))"; done
[ "${NORESTART:-0}" = 1 ] || { $SYSTEMCTL restart clinic-finance && echo "clinic-finance restarted"; }
