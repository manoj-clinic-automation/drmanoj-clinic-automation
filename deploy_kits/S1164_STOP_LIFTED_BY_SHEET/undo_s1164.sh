#!/bin/bash
# undo_s1164.sh · kit S1164_STOP_LIFTED_BY_SHEET -- both files back from their .bak_S1164_* copies, then clinic-finance restarted. Refused when
# a file has changed since. A stop the kit already lifted stays lifted (his word 'ok build'; his Out of stock page shows the rows). Without
# the undo, setting s778.lift_by_sheet = 0 stops the lifting with the files in place.
set -u
KIT="S1164_STOP_LIFTED_BY_SHEET"; KDIR="$(cd "$(dirname "$0")" && pwd)"; ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
back=0
for r in "finance/order_s778.py 34c86e62" "finance/owner_book.py e88e7826"; do N="${r%% *}"; P="${r#* }"
  if [ "$(m5 "$ROOT/$N" | cut -c1-8)" = "$P" ]; then echo "   $N already back"; back=$((back+1)); continue; fi
  [ "$(m5 "$ROOT/$N")" = "$(to_of "$N")" ] || { echo "!! $ROOT/$N is not S1164's -- a later change. STOP, not put back. Tell Claude."; exit 1; }
  [ -f "$ROOT/$N.bak_S1164_$P" ] || { echo "!! $ROOT/$N.bak_S1164_$P is missing - STOP, not put back. Tell Claude."; exit 1; }
  \cp -p "$ROOT/$N.bak_S1164_$P" "$ROOT/$N"; echo "   $N $( [ "$(m5 "$ROOT/$N" | cut -c1-8)" = "$P" ] && echo "back at $P" || echo 'NOT BACK')"; done
[ "$back" = 2 ] && { echo "$KIT: the files were already back; UNDONE"; exit 0; }
"$SYSTEMCTL" restart clinic-finance && echo "   clinic-finance restarted"
echo "$KIT: UNDONE"
