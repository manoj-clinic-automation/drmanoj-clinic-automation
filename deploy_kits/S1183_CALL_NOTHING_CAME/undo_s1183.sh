#!/bin/bash
# undo_s1183.sh · kit S1183_CALL_NOTHING_CAME -- book.pages loses 'call'; order_track.py and porders_s454.py back from their .bak_S1183_*
# copies; clinic-finance restarted. Refused when a file has changed since.
set -u
KIT="S1183_CALL_NOTHING_CAME"; KDIR="$(cd "$(dirname "$0")" && pwd)"; ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
VPY="${VPY:-/root/wa/venv/bin/python3}"; LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"
FILES=("finance/order_track.py 2879fe4c" "finance/porders_s454.py 552f43d7")
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
for r in "${FILES[@]}"; do N="${r%% *}"; P="${r#* }"
  if [ "$(m5 "$ROOT/$N" | cut -c1-8)" != "$P" ]; then
    [ "$(m5 "$ROOT/$N")" = "$(to_of "$N")" ] || { echo "!! $ROOT/$N is not S1183's -- a later change. STOP, nothing put back. Tell Claude."; exit 1; }
    [ -f "$ROOT/$N.bak_S1183_$P" ] || { echo "!! $ROOT/$N.bak_S1183_$P is missing - STOP, nothing put back. Tell Claude."; exit 1; }
  fi
done
(cd /tmp && "$VPY" -c "
import sqlite3, sys
c = sqlite3.connect(sys.argv[1], timeout=30)
r = c.execute(\"SELECT value FROM setting WHERE key='book.pages'\").fetchone()
w = [p for p in str((r[0] if r else '') or '').split(',') if p.strip() and p.strip().lower() != 'call']
if r: c.execute(\"UPDATE setting SET value=? WHERE key='book.pages'\", (','.join(w),))
c.commit(); print('   book.pages without call')" "$LIVE_DB")
for r in "${FILES[@]}"; do N="${r%% *}"; P="${r#* }"
  [ "$(m5 "$ROOT/$N" | cut -c1-8)" = "$P" ] || \cp -p "$ROOT/$N.bak_S1183_$P" "$ROOT/$N"
  echo "   $N $( [ "$(m5 "$ROOT/$N" | cut -c1-8)" = "$P" ] && echo "back at $P" || echo 'NOT BACK')"
done
"$SYSTEMCTL" restart clinic-finance && echo "   clinic-finance restarted"
echo "$KIT: UNDONE"
