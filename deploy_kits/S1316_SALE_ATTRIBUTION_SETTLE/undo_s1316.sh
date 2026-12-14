#!/bin/bash
# undo_s1316.sh -- S1316_SALE_ATTRIBUTION_SETTLE back out: FIRST every settled line back in the review queue as it was parked (while the file
# that knows how is in place), THEN finance_ingest.py from its backup. The finance.db backup the install made stays beside it, untouched.
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; APY="${APY:-/usr/bin/python3}"; LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"
if grep -q "def s1316_undo" "$ROOT/finance/finance_ingest.py" 2>/dev/null; then
  (cd "$ROOT/finance" && "$APY" -W ignore -B -c "
import sqlite3, finance_ingest as F
con = sqlite3.connect('$LIVE_DB', timeout=60)
n = F.s1316_undo(con)
con.commit()
print('lines put back in review:', n)")
fi
B="$ROOT/finance/finance_ingest.py.bak_S1316_79ba701f"
[ -s "$B" ] && \cp -p "$B" "$ROOT/finance/finance_ingest.py" && echo "finance_ingest.py restored ($(md5sum "$ROOT/finance/finance_ingest.py" | cut -c1-8))"
[ "${NORESTART:-0}" = 1 ] || { $SYSTEMCTL restart clinic-finance && echo "clinic-finance restarted"; }
