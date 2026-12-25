#!/bin/bash
# undo_s1629.sh -- S1629_STATIONERY_LAST_CAME: stk_numbers.py back to S1628's 040dabbc from its backup, the scan app restarted.
set -u
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; ASVC="${ASVC:-assetapp}"
OT="$ROOT/assetapp/stk_numbers.py"; BAK="$OT.bak_S1629_040dabbc"
[ -f "$BAK" ] || { echo "!! no backup $BAK - nothing changed"; exit 1; }
\cp -p "$BAK" "$OT" && [ "$(md5sum "$OT" | cut -d' ' -f1)" = "040dabbc7aa813d8f4ecfef72278f46e" ] || { echo "!! the backup did not go back"; exit 1; }
"$SYSTEMCTL" restart "$ASVC"
echo "S1629 UNDONE: stk_numbers.py 040dabbc, $ASVC restarted"
