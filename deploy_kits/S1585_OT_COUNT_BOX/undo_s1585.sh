#!/bin/bash
# undo_s1585.sh -- S1585_OT_COUNT_BOX: ot_count.py back to ea6306b9 from its backup (the injection box inside Injections again), the scan app restarted.
set -u
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; ASVC="${ASVC:-assetapp}"
OT="$ROOT/assetapp/ot_count.py"; BAK="$OT.bak_S1585_ea6306b9"
[ -f "$BAK" ] || { echo "!! no backup $BAK - nothing changed"; exit 1; }
\cp -p "$BAK" "$OT" && [ "$(md5sum "$OT" | cut -d' ' -f1)" = "ea6306b9099cc549de884e3e5a2c9346" ] || { echo "!! the backup did not go back"; exit 1; }
"$SYSTEMCTL" restart "$ASVC"
echo "S1585 UNDONE: ot_count.py ea6306b9, $ASVC restarted"
