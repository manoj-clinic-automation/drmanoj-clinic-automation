#!/bin/bash
# undo_s1633.sh -- S1633_STATIONERY_HISTORY: stk_numbers.py back to S1630's ab137b9e from its backup, stk_history.py taken away, the scan app restarted.
set -u
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; ASVC="${ASVC:-assetapp}"
SN="$ROOT/assetapp/stk_numbers.py"; HF="$ROOT/assetapp/stk_history.py"; BAK="$SN.bak_S1633_ab137b9e"
[ -f "$BAK" ] || { echo "!! no backup $BAK - nothing changed"; exit 1; }
\cp -p "$BAK" "$SN" && [ "$(md5sum "$SN" | cut -d' ' -f1)" = "ab137b9e406f6f364d38e20b8f1efaad" ] || { echo "!! the backup did not go back"; exit 1; }
[ -e "$HF" ] && mv -f "$HF" "$HF.off_S1633_$(date +%Y%m%d_%H%M%S)"
"$SYSTEMCTL" restart "$ASVC"
echo "S1633 UNDONE: stk_numbers.py ab137b9e, stk_history.py off, $ASVC restarted"
