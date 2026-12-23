#!/bin/bash
# undo_s1584.sh -- S1584_OT_FIRST_COUNT: asset_register.py back to bc562dd4 from its backup, ot_count.py moved aside, the scan app restarted.
# The count page is then the old shelf count again. Counts, expiries and shelves typed in stay in the store (they are its data); 'shelf 1-3' then shows as the almirah alone.
set -u
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; ASVC="${ASVC:-assetapp}"
AR="$ROOT/assetapp/asset_register.py"; BAK="$AR.bak_S1584_bc562dd4"; OT="$ROOT/assetapp/ot_count.py"
[ -f "$BAK" ] || { echo "!! no backup $BAK - nothing changed"; exit 1; }
\cp -p "$BAK" "$AR" && [ "$(md5sum "$AR" | cut -d' ' -f1)" = "bc562dd48f462f451d7b61bd16ccb95a" ] || { echo "!! the backup did not go back"; exit 1; }
[ -f "$OT" ] && mv -f "$OT" "$OT.undone_$(date +%Y%m%d_%H%M%S)"
"$SYSTEMCTL" restart "$ASVC"
echo "S1584 UNDONE: asset_register.py bc562dd4, ot_count.py moved aside, $ASVC restarted"
