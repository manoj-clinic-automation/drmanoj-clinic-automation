#!/bin/bash
# undo_s1562.sh -- S1562_OT_DRUMS: asset_register.py back to de3707e7 from its backup, ot_drums.py moved aside, the scan app restarted.
# The otd_* tables and any photos stay (nothing reads them without the module).
set -u
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; ASVC="${ASVC:-assetapp}"
AR="$ROOT/assetapp/asset_register.py"; BAK="$AR.bak_S1562_de3707e7"; OT="$ROOT/assetapp/ot_drums.py"
[ -f "$BAK" ] || { echo "!! no backup $BAK - nothing changed"; exit 1; }
\cp -p "$BAK" "$AR" && [ "$(md5sum "$AR" | cut -d' ' -f1)" = "de3707e77e6fdb25173bbb281dbb9704" ] || { echo "!! the backup did not go back"; exit 1; }
[ -f "$OT" ] && mv -f "$OT" "$OT.undone_$(date +%Y%m%d_%H%M%S)"
"$SYSTEMCTL" restart "$ASVC"
echo "S1562 UNDONE: asset_register.py de3707e7, ot_drums.py moved aside, $ASVC restarted"
