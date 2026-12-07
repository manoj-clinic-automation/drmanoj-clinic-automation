#!/bin/bash
# undo_s1157.sh · kit S1157_SYSORDER_ON_THE_WAY -- 'sysorder' taken out of book.pages, order_rules.py back from its .bak_S1157_* copy, then
# clinic-finance restarted. Refused when the file has changed since. The other words of book.pages are left as they are.
set -u
KIT="S1157_SYSORDER_ON_THE_WAY"; KDIR="$(cd "$(dirname "$0")" && pwd)"; ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
VPY="${VPY:-/root/wa/venv/bin/python3}"; LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"
N="finance/order_rules.py"; P="7201cf1a"
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
(cd /tmp && "$VPY" -c "
import sqlite3,sys
c=sqlite3.connect(sys.argv[1], timeout=30); r=c.execute(\"SELECT value FROM setting WHERE key='book.pages'\").fetchone()
if r:
    v=','.join(p.strip() for p in str(r[0] or '').split(',') if p.strip() and p.strip().lower()!='sysorder')
    c.execute(\"UPDATE setting SET value=? WHERE key='book.pages'\", (v,)); c.commit(); print('   book.pages now', repr(v))" "$LIVE_DB")
if [ "$(m5 "$ROOT/$N" | cut -c1-8)" = "$P" ]; then echo "$KIT: the file was already back; UNDONE"; exit 0; fi
[ "$(m5 "$ROOT/$N")" = "$(to_of "$N")" ] || { echo "!! $ROOT/$N is not S1157's -- a later change. STOP, the file is not put back ('sysorder' is out). Tell Claude."; exit 1; }
[ -f "$ROOT/$N.bak_S1157_$P" ] || { echo "!! $ROOT/$N.bak_S1157_$P is missing - STOP, the file is not put back ('sysorder' is out). Tell Claude."; exit 1; }
\cp -p "$ROOT/$N.bak_S1157_$P" "$ROOT/$N"; echo "   $N $( [ "$(m5 "$ROOT/$N" | cut -c1-8)" = "$P" ] && echo "back at $P" || echo 'NOT BACK')"
"$SYSTEMCTL" restart clinic-finance && echo "   clinic-finance restarted"
echo "$KIT: UNDONE"
