#!/bin/bash
# undo_s1182.sh · kit S1182_NIGHT_CHECKS_AGREE -- book.pages loses 'carry'; the carries this kit closed (dropped_by book_came / book_dropped)
# open again; data_doctor.py and order_track.py back from their .bak_S1182_* copies; clinic-finance restarted. Refused when a file has
# changed since.
set -u
KIT="S1182_NIGHT_CHECKS_AGREE"; KDIR="$(cd "$(dirname "$0")" && pwd)"; ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
VPY="${VPY:-/root/wa/venv/bin/python3}"; LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"
FILES=("finance/data_doctor.py 9d8b4383" "finance/order_track.py d7ee352e")
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
for r in "${FILES[@]}"; do N="${r%% *}"; P="${r#* }"
  if [ "$(m5 "$ROOT/$N" | cut -c1-8)" != "$P" ]; then
    [ "$(m5 "$ROOT/$N")" = "$(to_of "$N")" ] || { echo "!! $ROOT/$N is not S1182's -- a later change. STOP, nothing put back. Tell Claude."; exit 1; }
    [ -f "$ROOT/$N.bak_S1182_$P" ] || { echo "!! $ROOT/$N.bak_S1182_$P is missing - STOP, nothing put back. Tell Claude."; exit 1; }
  fi
done
(cd /tmp && "$VPY" -c "
import sqlite3, sys
c = sqlite3.connect(sys.argv[1], timeout=30)
r = c.execute(\"SELECT value FROM setting WHERE key='book.pages'\").fetchone()
w = [p for p in str((r[0] if r else '') or '').split(',') if p.strip() and p.strip().lower() != 'carry']
if r: c.execute(\"UPDATE setting SET value=? WHERE key='book.pages'\", (','.join(w),))
n = c.execute(\"UPDATE order_carry SET dropped_at=NULL, dropped_by=NULL WHERE dropped_by IN ('book_came','book_dropped') AND done_at IS NULL\").rowcount
c.commit(); print('   book.pages without carry; carries opened again: %d' % n)" "$LIVE_DB")
for r in "${FILES[@]}"; do N="${r%% *}"; P="${r#* }"
  [ "$(m5 "$ROOT/$N" | cut -c1-8)" = "$P" ] || \cp -p "$ROOT/$N.bak_S1182_$P" "$ROOT/$N"
  echo "   $N $( [ "$(m5 "$ROOT/$N" | cut -c1-8)" = "$P" ] && echo "back at $P" || echo 'NOT BACK')"
done
"$SYSTEMCTL" restart clinic-finance && echo "   clinic-finance restarted"
echo "$KIT: UNDONE"
