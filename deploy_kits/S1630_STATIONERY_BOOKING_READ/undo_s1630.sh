#!/bin/bash
# undo_s1630.sh -- S1630_STATIONERY_BOOKING_READ: stk_numbers.py back to S1629's 46906072 from its backup, the scan app restarted.
set -u
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; ASVC="${ASVC:-assetapp}"
OT="$ROOT/assetapp/stk_numbers.py"; BAK="$OT.bak_S1630_46906072"
[ -f "$BAK" ] || { echo "!! no backup $BAK - nothing changed"; exit 1; }
\cp -p "$BAK" "$OT" && [ "$(md5sum "$OT" | cut -d' ' -f1)" = "46906072450860a3fd3745f76f1db462" ] || { echo "!! the backup did not go back"; exit 1; }
"$SYSTEMCTL" restart "$ASVC"
echo "S1630 UNDONE: stk_numbers.py 46906072, $ASVC restarted"
