#!/bin/bash
# undo_s1161.sh · kit S1161_SCAN_DUTY_ON_BOOK -- the row 'reception.bill_scan_orders' deleted (the duty map v30 then counts the old order
# half, word for word), order_due_book.py, order_flow_due.py and porders_s454.py back from their .bak_S1161_* copies, clinic-finance
# restarted. Refused per file when it has changed since. The duty map v30 stays (without the row it IS the old count).
set -u
KIT="S1161_SCAN_DUTY_ON_BOOK"; KDIR="$(cd "$(dirname "$0")" && pwd)"; ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
VPY="${VPY:-/root/wa/venv/bin/python3}"; LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
bad=0
for r in "finance/order_flow_due.py 715e6df8" "finance/porders_s454.py 387299a0" "finance/order_due_book.py 12f9ac36"; do N="${r%% *}"; P="${r#* }"
  if [ "$(m5 "$ROOT/$N" | cut -c1-8)" = "$P" ]; then echo "   $N already back at $P"; continue; fi
  [ "$(m5 "$ROOT/$N")" = "$(to_of "$N")" ] || { echo "!! $ROOT/$N is not S1161's -- a later change; left as it is. Tell Claude."; bad=1; continue; }
  [ -f "$ROOT/$N.bak_S1161_$P" ] || { echo "!! $ROOT/$N.bak_S1161_$P is missing -- left as it is. Tell Claude."; bad=1; continue; }
  \cp -p "$ROOT/$N.bak_S1161_$P" "$ROOT/$N"; echo "   $N $( [ "$(m5 "$ROOT/$N" | cut -c1-8)" = "$P" ] && echo "back at $P" || echo 'NOT BACK')"
done
(cd /tmp && "$VPY" -c "
import sqlite3,sys
c=sqlite3.connect(sys.argv[1], timeout=30)
if c.execute(\"SELECT 1 FROM sqlite_master WHERE name='order_flow_due'\").fetchone():
    c.execute(\"DELETE FROM order_flow_due WHERE duty='reception.bill_scan_orders'\"); c.commit()
print('   the row reception.bill_scan_orders taken out')" "$LIVE_DB")
"$SYSTEMCTL" restart clinic-finance && echo "   clinic-finance restarted"
[ "$bad" = 0 ] && echo "$KIT: UNDONE" || echo "$KIT: PARTLY UNDONE -- see above"
