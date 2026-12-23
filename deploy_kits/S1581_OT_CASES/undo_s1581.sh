#!/bin/bash
# undo_s1581.sh -- S1581_OT_CASES: asset_register.py back to 46617e65 from its backup, ot_cases.py moved aside, the scan app restarted.
# The OT store is then as before. The tables ots_case and ots_borrow stay, unread (kept for a re-install); nothing else was changed.
set -u
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; ASVC="${ASVC:-assetapp}"
AR="$ROOT/assetapp/asset_register.py"; BAK="$AR.bak_S1581_46617e65"; OT="$ROOT/assetapp/ot_cases.py"
[ -f "$BAK" ] || { echo "!! no backup $BAK - nothing changed"; exit 1; }
\cp -p "$BAK" "$AR" && [ "$(md5sum "$AR" | cut -d' ' -f1)" = "46617e65930298e1ffd808a8800749c8" ] || { echo "!! the backup did not go back"; exit 1; }
[ -f "$OT" ] && mv -f "$OT" "$OT.undone_$(date +%Y%m%d_%H%M%S)"
"$SYSTEMCTL" restart "$ASVC"
echo "S1581 UNDONE: asset_register.py 46617e65, ot_cases.py moved aside, $ASVC restarted"
