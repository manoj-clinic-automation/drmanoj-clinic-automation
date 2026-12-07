#!/bin/bash
# undo_s1163.sh · kit S1163_PRINT_FROM_CARDS -- order_sheet_pdf.py back from its .bak_S1163_* copy, then clinic-finance restarted. Refused when
# the file has changed since. (Without the undo, setting order.print_from_cards = 0 gives the rows as before with the file in place.)
set -u
KIT="S1163_PRINT_FROM_CARDS"; KDIR="$(cd "$(dirname "$0")" && pwd)"; ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
N="finance/order_sheet_pdf.py"; P="bc50e1d8"
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
if [ "$(m5 "$ROOT/$N" | cut -c1-8)" = "$P" ]; then echo "$KIT: the file was already back; UNDONE"; exit 0; fi
[ "$(m5 "$ROOT/$N")" = "$(to_of "$N")" ] || { echo "!! $ROOT/$N is not S1163's -- a later change. STOP, the file is not put back. Tell Claude."; exit 1; }
[ -f "$ROOT/$N.bak_S1163_$P" ] || { echo "!! $ROOT/$N.bak_S1163_$P is missing - STOP, the file is not put back. Tell Claude."; exit 1; }
\cp -p "$ROOT/$N.bak_S1163_$P" "$ROOT/$N"; echo "   $N $( [ "$(m5 "$ROOT/$N" | cut -c1-8)" = "$P" ] && echo "back at $P" || echo 'NOT BACK')"
"$SYSTEMCTL" restart clinic-finance && echo "   clinic-finance restarted"
echo "$KIT: UNDONE"
