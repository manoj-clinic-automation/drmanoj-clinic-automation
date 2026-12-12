#!/bin/bash
# undo_s1242.sh -- takes away the one link row S1242 added (Marg's SINGHAL AGENCIES -> his record SHINGHAL AGENCIES). Nothing else.
set -u; ROOT="${ROOT:-/root}"; VPY="${VPY:-/root/wa/venv/bin/python3}"; LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"
(cd /tmp && "$VPY" -c "
import sqlite3, sys
c = sqlite3.connect(sys.argv[1], timeout=30)
n = c.execute(\"DELETE FROM purchase_vendor_alias WHERE bill_norm='SINGHAL AGENCIES' AND who LIKE 'owner (S1242%'\").rowcount
c.commit()
left = c.execute(\"SELECT COUNT(*) FROM purchase_vendor_alias WHERE bill_norm='SINGHAL AGENCIES'\").fetchone()[0]
print('link rows taken away: %d; SINGHAL link rows left: %d' % (n, left))
" "$LIVE_DB")
