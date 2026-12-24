#!/bin/bash
# undo_s1597.sh -- S1597_BOOK_READS_FAMILY back out: order_book.py from its backup. The book is rebuilt by its own cron within ten
# minutes; a line the book wrote meanwhile (order_book_write) stays -- undo it with order_book.undo_writes_s1501 only if he asks.
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
B="$ROOT/finance/order_book.py.bak_S1597_b260cb9e"
[ -s "$B" ] && \cp -p "$B" "$ROOT/finance/order_book.py" && echo "order_book.py restored ($(md5sum "$ROOT/finance/order_book.py" | cut -c1-8))"
[ "${NORESTART:-0}" = 1 ] || { $SYSTEMCTL restart clinic-finance && echo "clinic-finance restarted"; }
