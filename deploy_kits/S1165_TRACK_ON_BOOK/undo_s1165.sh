#!/bin/bash
# undo_s1165.sh · kit S1165_TRACK_ON_BOOK -- 'track' taken out of book.pages, order_track_page.py and order_s778.py back from their
# .bak_S1165_* copies, the new order_track_book.py taken out, then clinic-finance restarted. Refused when a file has changed since.
# The other words of book.pages stay.
set -u
KIT="S1165_TRACK_ON_BOOK"; KDIR="$(cd "$(dirname "$0")" && pwd)"; ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
VPY="${VPY:-/root/wa/venv/bin/python3}"; LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"
FILES=("finance/order_track_page.py 37870161" "finance/order_s778.py 9a040be2"); NEW="finance/order_track_book.py"
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
(cd /tmp && "$VPY" -c "
import sqlite3,sys
c=sqlite3.connect(sys.argv[1], timeout=30); r=c.execute(\"SELECT value FROM setting WHERE key='book.pages'\").fetchone()
if r:
    v=','.join(p.strip() for p in str(r[0] or '').split(',') if p.strip() and p.strip().lower()!='track')
    c.execute(\"UPDATE setting SET value=? WHERE key='book.pages'\", (v,)); c.commit(); print('   book.pages now', repr(v))" "$LIVE_DB")
for r in "${FILES[@]}"; do N="${r%% *}"; P="${r#* }"
  if [ "$(m5 "$ROOT/$N" | cut -c1-8)" != "$P" ]; then
    [ "$(m5 "$ROOT/$N")" = "$(to_of "$N")" ] || { echo "!! $ROOT/$N is not S1165's -- a later change. STOP, the files are not put back ('track' is out). Tell Claude."; exit 1; }
    [ -f "$ROOT/$N.bak_S1165_$P" ] || { echo "!! $ROOT/$N.bak_S1165_$P is missing - STOP, the files are not put back ('track' is out). Tell Claude."; exit 1; }
  fi
done
for r in "${FILES[@]}"; do N="${r%% *}"; P="${r#* }"
  [ "$(m5 "$ROOT/$N" | cut -c1-8)" = "$P" ] || \cp -p "$ROOT/$N.bak_S1165_$P" "$ROOT/$N"
  echo "   $N $( [ "$(m5 "$ROOT/$N" | cut -c1-8)" = "$P" ] && echo "back at $P" || echo 'NOT BACK')"
done
if [ -e "$ROOT/$NEW" ]; then
  [ "$(m5 "$ROOT/$NEW")" = "$(to_of "$NEW")" ] && rm -f "$ROOT/$NEW" && echo "   $NEW taken out" || echo "   $NEW is not S1165's -- left in place; tell Claude"
else
  echo "   $NEW taken out"
fi
"$SYSTEMCTL" restart clinic-finance && echo "   clinic-finance restarted"
echo "$KIT: UNDONE"
