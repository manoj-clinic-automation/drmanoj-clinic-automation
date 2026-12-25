#!/bin/bash
# undo_s1628.sh -- S1628_STATIONERY_NUMBERS_RANGES: stk_numbers.py back to S1626's 9423002a from its backup, the scan app restarted.
# Prints saved through it stay (real prints, each with its challan in the note); the table stk_numfor_part stays unused.
set -u
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; ASVC="${ASVC:-assetapp}"
OT="$ROOT/assetapp/stk_numbers.py"; BAK="$OT.bak_S1628_9423002a"
[ -f "$BAK" ] || { echo "!! no backup $BAK - nothing changed"; exit 1; }
\cp -p "$BAK" "$OT" && [ "$(md5sum "$OT" | cut -d' ' -f1)" = "9423002afbf306d19903e3bcf183c65f" ] || { echo "!! the backup did not go back"; exit 1; }
"$SYSTEMCTL" restart "$ASVC"
echo "S1628 UNDONE: stk_numbers.py 9423002a, $ASVC restarted"
