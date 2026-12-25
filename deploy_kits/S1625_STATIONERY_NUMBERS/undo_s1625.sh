#!/bin/bash
# undo_s1625.sh -- S1625_STATIONERY_NUMBERS: stationery.py back to ff8f3bdd from its backup, stk_numbers.py moved aside, the scan app
# restarted. The prints saved through it stay (they are real prints, each with its challan in the note); the table stk_numfor stays unused.
set -u
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; ASVC="${ASVC:-assetapp}"
ST="$ROOT/assetapp/stationery.py"; SN="$ROOT/assetapp/stk_numbers.py"; BAK="$ST.bak_S1625_ff8f3bdd"
[ -f "$BAK" ] || { echo "!! no backup $BAK - nothing changed"; exit 1; }
\cp -p "$BAK" "$ST" && [ "$(md5sum "$ST" | cut -d' ' -f1)" = "ff8f3bdd610df9c35222f8c50c1f7959" ] || { echo "!! the backup did not go back"; exit 1; }
[ -f "$SN" ] && mv -f "$SN" "$SN.undone_$(date +%Y%m%d_%H%M%S)"
"$SYSTEMCTL" restart "$ASVC"
echo "S1625 UNDONE: stationery.py ff8f3bdd, stk_numbers.py moved aside, $ASVC restarted (prints already saved are kept)"
