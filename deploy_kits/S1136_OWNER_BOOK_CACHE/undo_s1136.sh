#!/bin/bash
# undo_s1136.sh · kit S1136_OWNER_BOOK_CACHE -- owner_book.py back from its .bak_S1136_* copy (S1134's version), then clinic-finance restarted.
# Refused when the file has changed since. No setting is touched.
set -u
KIT="S1136_OWNER_BOOK_CACHE"; KDIR="$(cd "$(dirname "$0")" && pwd)"; ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
N="finance/owner_book.py"; P="a7ba8ba3"
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
if [ "$(m5 "$ROOT/$N" | cut -c1-8)" = "$P" ]; then echo "$KIT: nothing to undo"; exit 0; fi
[ "$(m5 "$ROOT/$N")" = "$(to_of "$N")" ] || { echo "!! $ROOT/$N is not S1136's -- a later change. STOP, nothing undone. Tell Claude."; exit 1; }
[ -f "$ROOT/$N.bak_S1136_$P" ] || { echo "!! $ROOT/$N.bak_S1136_$P is missing - STOP, nothing undone. Tell Claude."; exit 1; }
\cp -p "$ROOT/$N.bak_S1136_$P" "$ROOT/$N"; echo "   $N $( [ "$(m5 "$ROOT/$N" | cut -c1-8)" = "$P" ] && echo "back at $P" || echo 'NOT BACK')"
"$SYSTEMCTL" restart clinic-finance && echo "   clinic-finance restarted"
echo "$KIT: UNDONE"
