#!/bin/bash
# undo_s1576.sh -- S1576_DESK_PHONE: asset_register.py back to c9e52f54 from its backup, desk_mobile.py moved aside, the scan app restarted.
# The desk is then as before on every screen. No data was changed by this kit.
set -u
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; ASVC="${ASVC:-assetapp}"
AR="$ROOT/assetapp/asset_register.py"; BAK="$AR.bak_S1576_c9e52f54"; OT="$ROOT/assetapp/desk_mobile.py"
[ -f "$BAK" ] || { echo "!! no backup $BAK - nothing changed"; exit 1; }
\cp -p "$BAK" "$AR" && [ "$(md5sum "$AR" | cut -d' ' -f1)" = "c9e52f546be205380f57419634baea27" ] || { echo "!! the backup did not go back"; exit 1; }
[ -f "$OT" ] && mv -f "$OT" "$OT.undone_$(date +%Y%m%d_%H%M%S)"
"$SYSTEMCTL" restart "$ASVC"
echo "S1576 UNDONE: asset_register.py c9e52f54, desk_mobile.py moved aside, $ASVC restarted"
