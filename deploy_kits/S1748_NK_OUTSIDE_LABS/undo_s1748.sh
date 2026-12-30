#!/bin/bash
# undo_s1748.sh -- S1748_NK_OUTSIDE_LABS back out: the four files from their backups, clinic-finance restarted, the expenses read again as before. The rates he typed stay
# in the test master; the kit's own rows of expense_month stand apart, so that no total counts them.
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; APY="${APY:-/usr/bin/python3}"; DB="${LIVE_DB:-$ROOT/finance/finance.db}"
for p in finance/expense_feed.py:2e63907d finance/group_revenue.py:1d32e790 finance/lab_month.py:1acaab07 finance/lab_expense.py:210419b1; do
  f=${p%%:*}; B="$ROOT/$f.bak_S1748_${p##*:}"
  [ -s "$B" ] && \cp -p "$B" "$ROOT/$f" && echo "$f restored ($(md5sum "$ROOT/$f" | cut -c1-8))"; done
"$APY" -c "import sqlite3,sys; c=sqlite3.connect(sys.argv[1], timeout=60); c.execute(\"UPDATE expense_month SET basis='apart', note='S1748 was taken back' WHERE src='lab_out' OR (unit='lab' AND head='bills_machine')\"); c.commit()" "$DB" && echo "the kit's rows stand apart"
(cd /tmp && FINANCE_DB="$DB" TZ=Asia/Kolkata "$APY" -B "$ROOT/finance/expense_feed.py" read --by undo_S1748 | tail -1)
[ "${NORESTART:-0}" = 1 ] || { $SYSTEMCTL restart clinic-finance && echo "clinic-finance restarted"; }