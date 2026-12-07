#!/bin/bash
# undo_s1167.sh · kit S1167_RESCAN_ON_BOOK -- order_track_page.py back from its .bak_S1167_2cf99270 copy, then clinic-finance
# restarted. Refused when the file has changed since. No setting to take back (book.pages is S1165's).
set -u
KIT="S1167_RESCAN_ON_BOOK"; KDIR="$(cd "$(dirname "$0")" && pwd)"; ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
N="finance/order_track_page.py"; P="2cf99270"
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
if [ "$(m5 "$ROOT/$N" | cut -c1-8)" != "$P" ]; then
  [ "$(m5 "$ROOT/$N")" = "$(to_of "$N")" ] || { echo "!! $ROOT/$N is not S1167's -- a later change. STOP, nothing put back. Tell Claude."; exit 1; }
  [ -f "$ROOT/$N.bak_S1167_$P" ] || { echo "!! $ROOT/$N.bak_S1167_$P is missing - STOP, nothing put back. Tell Claude."; exit 1; }
  \cp -p "$ROOT/$N.bak_S1167_$P" "$ROOT/$N"
fi
echo "   $N $( [ "$(m5 "$ROOT/$N" | cut -c1-8)" = "$P" ] && echo "back at $P" || echo 'NOT BACK')"
"$SYSTEMCTL" restart clinic-finance && echo "   clinic-finance restarted"
echo "$KIT: UNDONE"
