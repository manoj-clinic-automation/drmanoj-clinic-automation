#!/bin/bash
# undo_s1162.sh · kit S1162_SCAN_DUTY_FROM_SCREEN -- the row 'reception.bill_scan_bills' deleted (the duty map v31 then counts the old
# Marg-bill half, word for word), order_flow_due.py back from its .bak_S1162_* copy. Refused when the file has changed since.
set -u
KIT="S1162_SCAN_DUTY_FROM_SCREEN"; KDIR="$(cd "$(dirname "$0")" && pwd)"; ROOT="${ROOT:-/root}"
VPY="${VPY:-/root/wa/venv/bin/python3}"; LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"
N="finance/order_flow_due.py"; P="f0bcdf69"
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
bad=0
if [ "$(m5 "$ROOT/$N" | cut -c1-8)" = "$P" ]; then echo "   $N already back at $P"
elif [ "$(m5 "$ROOT/$N")" != "$(to_of "$N")" ]; then echo "!! $ROOT/$N is not S1162's -- a later change; left as it is. Tell Claude."; bad=1
elif [ ! -f "$ROOT/$N.bak_S1162_$P" ]; then echo "!! $ROOT/$N.bak_S1162_$P is missing -- left as it is. Tell Claude."; bad=1
else \cp -p "$ROOT/$N.bak_S1162_$P" "$ROOT/$N"; echo "   $N $( [ "$(m5 "$ROOT/$N" | cut -c1-8)" = "$P" ] && echo "back at $P" || echo 'NOT BACK')"; fi
(cd /tmp && "$VPY" -c "
import sqlite3,sys
c=sqlite3.connect(sys.argv[1], timeout=30)
if c.execute(\"SELECT 1 FROM sqlite_master WHERE name='order_flow_due'\").fetchone():
    c.execute(\"DELETE FROM order_flow_due WHERE duty='reception.bill_scan_bills'\"); c.commit()
print('   the row reception.bill_scan_bills taken out')" "$LIVE_DB")
[ "$bad" = 0 ] && echo "$KIT: UNDONE" || echo "$KIT: PARTLY UNDONE -- see above"
