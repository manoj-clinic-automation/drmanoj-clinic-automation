#!/bin/bash
# undo_s1178.sh · kit S1178_BOOK_BILL_MATCH -- 'match' taken out of book.pages, order_book.py back from its .bak_S1178_* copy, then
# clinic-finance restarted. Refused when the file has changed since. The other words of book.pages stay. The book's next run rebuilds as before.
set -u
KIT="S1178_BOOK_BILL_MATCH"; KDIR="$(cd "$(dirname "$0")" && pwd)"; ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
VPY="${VPY:-/root/wa/venv/bin/python3}"; LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"
FILES=("finance/order_book.py 35988fbc")
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
(cd /tmp && "$VPY" -c "
import sqlite3,sys
c=sqlite3.connect(sys.argv[1], timeout=30); r=c.execute(\"SELECT value FROM setting WHERE key='book.pages'\").fetchone()
if r:
    v=','.join(p.strip() for p in str(r[0] or '').split(',') if p.strip() and p.strip().lower()!='match')
    c.execute(\"UPDATE setting SET value=? WHERE key='book.pages'\", (v,)); c.commit(); print('   book.pages now', repr(v))" "$LIVE_DB")
for r in "${FILES[@]}"; do N="${r%% *}"; P="${r#* }"
  if [ "$(m5 "$ROOT/$N" | cut -c1-8)" != "$P" ]; then
    [ "$(m5 "$ROOT/$N")" = "$(to_of "$N")" ] || { echo "!! $ROOT/$N is not S1178's -- a later change. STOP, the file is not put back ('match' is out). Tell Claude."; exit 1; }
    [ -f "$ROOT/$N.bak_S1178_$P" ] || { echo "!! $ROOT/$N.bak_S1178_$P is missing - STOP, the file is not put back ('match' is out). Tell Claude."; exit 1; }
  fi
done
for r in "${FILES[@]}"; do N="${r%% *}"; P="${r#* }"
  [ "$(m5 "$ROOT/$N" | cut -c1-8)" = "$P" ] || \cp -p "$ROOT/$N.bak_S1178_$P" "$ROOT/$N"
  echo "   $N $( [ "$(m5 "$ROOT/$N" | cut -c1-8)" = "$P" ] && echo "back at $P" || echo 'NOT BACK')"
done
"$SYSTEMCTL" restart clinic-finance && echo "   clinic-finance restarted"
echo "$KIT: UNDONE"
