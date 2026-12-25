#!/bin/bash
# undo_s1626.sh -- S1626_STATIONERY_NUMBERS_NK: stk_numbers.py back to S1625's b01171f6 from its backup, the scan app restarted.
set -u
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; ASVC="${ASVC:-assetapp}"
OT="$ROOT/assetapp/stk_numbers.py"; BAK="$OT.bak_S1626_b01171f6"
[ -f "$BAK" ] || { echo "!! no backup $BAK - nothing changed"; exit 1; }
\cp -p "$BAK" "$OT" && [ "$(md5sum "$OT" | cut -d' ' -f1)" = "b01171f64720b44c2c546b0b4df7c735" ] || { echo "!! the backup did not go back"; exit 1; }
"$SYSTEMCTL" restart "$ASVC"
echo "S1626 UNDONE: stk_numbers.py b01171f6, $ASVC restarted"
