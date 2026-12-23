#!/bin/bash
# undo_s1564.sh -- S1564_OT_STORE: asset_register.py back to 3ef64c4f from its backup, ot_store.py moved aside, the scan app restarted.
# The ots_* tables and any paper photos stay (nothing reads them without the module).
set -u
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; ASVC="${ASVC:-assetapp}"
AR="$ROOT/assetapp/asset_register.py"; BAK="$AR.bak_S1564_3ef64c4f"; OT="$ROOT/assetapp/ot_store.py"
[ -f "$BAK" ] || { echo "!! no backup $BAK - nothing changed"; exit 1; }
\cp -p "$BAK" "$AR" && [ "$(md5sum "$AR" | cut -d' ' -f1)" = "3ef64c4f9a4724f9f18b5a8eadfe7d6c" ] || { echo "!! the backup did not go back"; exit 1; }
[ -f "$OT" ] && mv -f "$OT" "$OT.undone_$(date +%Y%m%d_%H%M%S)"
"$SYSTEMCTL" restart "$ASVC"
echo "S1564 UNDONE: asset_register.py 3ef64c4f, ot_store.py moved aside, $ASVC restarted"
