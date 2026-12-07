#!/bin/bash
# undo_s1179.sh · kit S1179_SHORT_REORDER -- 'short' taken out of book.pages and short.since removed; the system's open re-order rows
# (order_s778_again by 'system:short', not yet ordered) cleared ('undo S1179') so no card carries them; order_flow_due.py, owner_book.py and
# order_sheet_pdf.py back from their .bak_S1179_* copies; order_short.py moved aside; clinic-finance restarted. Refused when a file has
# changed since. The rows stay as the record.
set -u
KIT="S1179_SHORT_REORDER"; KDIR="$(cd "$(dirname "$0")" && pwd)"; ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
VPY="${VPY:-/root/wa/venv/bin/python3}"; LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"
FILES=("finance/order_flow_due.py 3f065657" "finance/owner_book.py 64b8c6bc" "finance/order_sheet_pdf.py 924b1e59"); NEWF=("finance/order_short.py")
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
(cd /tmp && "$VPY" -c "
import sqlite3,sys,datetime
c=sqlite3.connect(sys.argv[1], timeout=30); r=c.execute(\"SELECT value FROM setting WHERE key='book.pages'\").fetchone()
if r:
    v=','.join(p.strip() for p in str(r[0] or '').split(',') if p.strip() and p.strip().lower()!='short')
    c.execute(\"UPDATE setting SET value=? WHERE key='book.pages'\", (v,)); print('   book.pages now', repr(v))
c.execute(\"DELETE FROM setting WHERE key='short.since'\")
n=0
if c.execute(\"SELECT 1 FROM sqlite_master WHERE name='order_s778_again'\").fetchone():
    n=c.execute(\"UPDATE order_s778_again SET cleared_at=?, cleared_by='undo S1179' WHERE by='system:short' AND done_at IS NULL AND cleared_at IS NULL\", (datetime.datetime.now().replace(microsecond=0).isoformat(),)).rowcount
c.commit(); print('   short.since removed; open system re-orders cleared:', n)" "$LIVE_DB")
for r in "${FILES[@]}"; do N="${r%% *}"; P="${r#* }"
  if [ "$(m5 "$ROOT/$N" | cut -c1-8)" != "$P" ]; then
    [ "$(m5 "$ROOT/$N")" = "$(to_of "$N")" ] || { echo "!! $ROOT/$N is not S1179's -- a later change. STOP, the files are not put back ('short' is out). Tell Claude."; exit 1; }
    [ -f "$ROOT/$N.bak_S1179_$P" ] || { echo "!! $ROOT/$N.bak_S1179_$P is missing - STOP, the files are not put back ('short' is out). Tell Claude."; exit 1; }
  fi
done
for r in "${FILES[@]}"; do N="${r%% *}"; P="${r#* }"
  [ "$(m5 "$ROOT/$N" | cut -c1-8)" = "$P" ] || \cp -p "$ROOT/$N.bak_S1179_$P" "$ROOT/$N"
  echo "   $N $( [ "$(m5 "$ROOT/$N" | cut -c1-8)" = "$P" ] && echo "back at $P" || echo 'NOT BACK')"
done
for N in "${NEWF[@]}"; do [ -f "$ROOT/$N" ] && mv -f "$ROOT/$N" "$ROOT/$N.removed_S1179_$(date +%Y%m%d_%H%M%S)" && echo "   $N moved aside"; done
"$SYSTEMCTL" restart clinic-finance && echo "   clinic-finance restarted"
echo "$KIT: UNDONE"
