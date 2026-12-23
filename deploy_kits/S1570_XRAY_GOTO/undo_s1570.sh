#!/bin/bash
# undo_s1570.sh -- S1570_XRAY_GOTO: scanapp_home.py back to 609b488f from its backup, the scan app restarted.
set -u
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; ASVC="${ASVC:-assetapp}"
F="$ROOT/assetapp/scanapp_home.py"; BAK="$F.bak_S1570_609b488f"
[ -f "$BAK" ] || { echo "!! no backup $BAK - nothing changed"; exit 1; }
\cp -p "$BAK" "$F" && [ "$(md5sum "$F" | cut -d' ' -f1)" = "609b488ff157abcb69841ea031182c57" ] || { echo "!! the backup did not go back"; exit 1; }
"$SYSTEMCTL" restart "$ASVC"
echo "S1570 UNDONE: scanapp_home.py 609b488f, $ASVC restarted"
