#!/bin/bash
# undo_s1596.sh -- S1596_OT_COUNT_EXPIRIES: ot_count.py back to f4ada19e from its backup, the scan app restarted.
# The table ots_lot stays in assets.db: the old file never reads it, and the counts already typed stay on their lines.
set -u
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; ASVC="${ASVC:-assetapp}"
OT="$ROOT/assetapp/ot_count.py"; BAK="$OT.bak_S1596_f4ada19e"
[ -f "$BAK" ] || { echo "!! no backup $BAK - nothing changed"; exit 1; }
\cp -p "$BAK" "$OT" && [ "$(md5sum "$OT" | cut -d' ' -f1)" = "f4ada19e2083d8fd5126251d8bd35e47" ] || { echo "!! the backup did not go back"; exit 1; }
"$SYSTEMCTL" restart "$ASVC"
echo "S1596 UNDONE: ot_count.py f4ada19e, $ASVC restarted (the table ots_lot left in place, unused)"
