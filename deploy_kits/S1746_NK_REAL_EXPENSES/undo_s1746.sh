#!/bin/bash
# undo_s1746.sh -- S1746_NK_REAL_EXPENSES back out: three files from their backups, the new one set aside, clinic-finance restarted, the expenses read again the
# old way. What was typed (lab_expense_entry) is kept; the kit's own rows of expense_month stand apart, so that no total counts them.
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; APY="${APY:-/usr/bin/python3}"; DB="${LIVE_DB:-$ROOT/finance/finance.db}"
for p in finance/expense_feed.py:ac1fd3a3 finance/group_revenue.py:8cb20957 finance/lab_month.py:c9a23030; do
  f=${p%%:*}; B="$ROOT/$f.bak_S1746_${p##*:}"
  [ -s "$B" ] && \cp -p "$B" "$ROOT/$f" && echo "$f restored ($(md5sum "$ROOT/$f" | cut -c1-8))"; done
[ -e "$ROOT/finance/lab_expense.py" ] && mv -f "$ROOT/finance/lab_expense.py" "$ROOT/finance/lab_expense.py.off_S1746" && echo "lab_expense.py set aside"
"$APY" -c "import sqlite3,sys; c=sqlite3.connect(sys.argv[1], timeout=60); c.execute(\"UPDATE expense_month SET basis='apart', note='S1746 was taken back' WHERE src IN ('lab_bills','lab_misc')\"); c.commit()" "$DB" && echo "the kit's rows stand apart"
(cd /tmp && FINANCE_DB="$DB" TZ=Asia/Kolkata "$APY" -B "$ROOT/finance/expense_feed.py" read --by undo_S1746 | tail -1)
[ "${NORESTART:-0}" = 1 ] || { $SYSTEMCTL restart clinic-finance && echo "clinic-finance restarted"; }