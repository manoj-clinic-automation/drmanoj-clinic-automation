#!/bin/bash
# undo_s1160.sh · kit S1160_FLOW_ON_BOOK -- 'flow' taken out of book.pages, order_flow.py back from its .bak_S1160_* copy, the new
# order_due_book.py taken out, then clinic-finance restarted. Refused when a file has changed since. The other words of book.pages stay.
set -u
KIT="S1160_FLOW_ON_BOOK"; KDIR="$(cd "$(dirname "$0")" && pwd)"; ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
VPY="${VPY:-/root/wa/venv/bin/python3}"; LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"
N="finance/order_flow.py"; P="7cc9cdca"; NEW="finance/order_due_book.py"
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
(cd /tmp && "$VPY" -c "
import sqlite3,sys
c=sqlite3.connect(sys.argv[1], timeout=30); r=c.execute(\"SELECT value FROM setting WHERE key='book.pages'\").fetchone()
if r:
    v=','.join(p.strip() for p in str(r[0] or '').split(',') if p.strip() and p.strip().lower()!='flow')
    c.execute(\"UPDATE setting SET value=? WHERE key='book.pages'\", (v,)); c.commit(); print('   book.pages now', repr(v))" "$LIVE_DB")
if [ "$(m5 "$ROOT/$N" | cut -c1-8)" = "$P" ] && [ ! -e "$ROOT/$NEW" ]; then echo "$KIT: the files were already back; UNDONE"; exit 0; fi
if [ "$(m5 "$ROOT/$N" | cut -c1-8)" != "$P" ]; then
  [ "$(m5 "$ROOT/$N")" = "$(to_of "$N")" ] || { echo "!! $ROOT/$N is not S1160's -- a later change. STOP, the file is not put back ('flow' is out). Tell Claude."; exit 1; }
  [ -f "$ROOT/$N.bak_S1160_$P" ] || { echo "!! $ROOT/$N.bak_S1160_$P is missing - STOP, the file is not put back ('flow' is out). Tell Claude."; exit 1; }
  \cp -p "$ROOT/$N.bak_S1160_$P" "$ROOT/$N"
fi
echo "   $N $( [ "$(m5 "$ROOT/$N" | cut -c1-8)" = "$P" ] && echo "back at $P" || echo 'NOT BACK')"
if [ -e "$ROOT/$NEW" ]; then
  [ "$(m5 "$ROOT/$NEW")" = "$(to_of "$NEW")" ] && rm -f "$ROOT/$NEW" && echo "   $NEW taken out" || echo "   $NEW is not S1160's -- left in place; tell Claude"
fi
"$SYSTEMCTL" restart clinic-finance && echo "   clinic-finance restarted"
echo "$KIT: UNDONE"
