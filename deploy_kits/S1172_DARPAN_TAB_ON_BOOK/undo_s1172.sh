#!/bin/bash
# undo_s1172.sh · kit S1172_DARPAN_TAB_ON_BOOK -- 'dtab' taken out of book.pages, order_track.py, order_d1053.py and order_flow.py back from their .bak_S1172_* copies, then
# clinic-finance restarted. Refused when a file has changed since. The other words of book.pages stay.
set -u
KIT="S1172_DARPAN_TAB_ON_BOOK"; KDIR="$(cd "$(dirname "$0")" && pwd)"; ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
VPY="${VPY:-/root/wa/venv/bin/python3}"; LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"
FILES=("finance/order_track.py 7084ca6e" "finance/order_d1053.py ae7d21a8" "finance/order_flow.py 78934f05")
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
(cd /tmp && "$VPY" -c "
import sqlite3,sys
c=sqlite3.connect(sys.argv[1], timeout=30); r=c.execute(\"SELECT value FROM setting WHERE key='book.pages'\").fetchone()
if r:
    v=','.join(p.strip() for p in str(r[0] or '').split(',') if p.strip() and p.strip().lower()!='dtab')
    c.execute(\"UPDATE setting SET value=? WHERE key='book.pages'\", (v,)); c.commit(); print('   book.pages now', repr(v))" "$LIVE_DB")
for r in "${FILES[@]}"; do N="${r%% *}"; P="${r#* }"
  if [ "$(m5 "$ROOT/$N" | cut -c1-8)" != "$P" ]; then
    [ "$(m5 "$ROOT/$N")" = "$(to_of "$N")" ] || { echo "!! $ROOT/$N is not S1172's -- a later change. STOP, the files are not put back ('dtab' is out). Tell Claude."; exit 1; }
    [ -f "$ROOT/$N.bak_S1172_$P" ] || { echo "!! $ROOT/$N.bak_S1172_$P is missing - STOP, the files are not put back ('dtab' is out). Tell Claude."; exit 1; }
  fi
done
for r in "${FILES[@]}"; do N="${r%% *}"; P="${r#* }"
  [ "$(m5 "$ROOT/$N" | cut -c1-8)" = "$P" ] || \cp -p "$ROOT/$N.bak_S1172_$P" "$ROOT/$N"
  echo "   $N $( [ "$(m5 "$ROOT/$N" | cut -c1-8)" = "$P" ] && echo "back at $P" || echo 'NOT BACK')"
done
"$SYSTEMCTL" restart clinic-finance && echo "   clinic-finance restarted"
echo "$KIT: UNDONE"
