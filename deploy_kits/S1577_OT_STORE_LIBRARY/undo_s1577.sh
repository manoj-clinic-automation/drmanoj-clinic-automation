#!/bin/bash
# undo_s1577.sh -- S1577_OT_STORE_LIBRARY: asset_register.py back to fe81dcc9 from its backup, ot_library_link.py moved aside, the scan app restarted.
# The OT store is then as before. The four lib_ columns stay on ots_item, unread (harmless); his links in them are kept for a re-install.
set -u
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; ASVC="${ASVC:-assetapp}"
AR="$ROOT/assetapp/asset_register.py"; BAK="$AR.bak_S1577_fe81dcc9"; OT="$ROOT/assetapp/ot_library_link.py"
[ -f "$BAK" ] || { echo "!! no backup $BAK - nothing changed"; exit 1; }
\cp -p "$BAK" "$AR" && [ "$(md5sum "$AR" | cut -d' ' -f1)" = "fe81dcc9e19ef8756711923e9859844a" ] || { echo "!! the backup did not go back"; exit 1; }
[ -f "$OT" ] && mv -f "$OT" "$OT.undone_$(date +%Y%m%d_%H%M%S)"
"$SYSTEMCTL" restart "$ASVC"
echo "S1577 UNDONE: asset_register.py fe81dcc9, ot_library_link.py moved aside, $ASVC restarted"
