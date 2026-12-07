#!/bin/bash
# undo_s1152.sh · kit S1152_BWS_NAMED_RECHECK -- purchase_statement.py back from its .bak_S1152_* copy, then clinic-finance restarted.
# Refused when the file has changed since. No setting is touched.
set -u
KIT="S1152_BWS_NAMED_RECHECK"; KDIR="$(cd "$(dirname "$0")" && pwd)"; ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
N="finance/purchase_statement.py"; P="41784e7d"
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
if [ "$(m5 "$ROOT/$N" | cut -c1-8)" = "$P" ]; then echo "$KIT: nothing to undo"; exit 0; fi
[ "$(m5 "$ROOT/$N")" = "$(to_of "$N")" ] || { echo "!! $ROOT/$N is not S1152's -- a later change. STOP, nothing undone. Tell Claude."; exit 1; }
[ -f "$ROOT/$N.bak_S1152_$P" ] || { echo "!! $ROOT/$N.bak_S1152_$P is missing - STOP, nothing undone. Tell Claude."; exit 1; }
\cp -p "$ROOT/$N.bak_S1152_$P" "$ROOT/$N"; echo "   $N $( [ "$(m5 "$ROOT/$N" | cut -c1-8)" = "$P" ] && echo "back at $P" || echo 'NOT BACK')"
"$SYSTEMCTL" restart clinic-finance && echo "   clinic-finance restarted"
echo "$KIT: UNDONE"
