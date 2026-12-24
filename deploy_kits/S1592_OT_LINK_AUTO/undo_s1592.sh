#!/bin/bash
# undo_s1592.sh -- S1592_OT_LINK_AUTO: ot_count.py back to 915d9972 from its backup, the epidural fold put back, the scan app restarted.
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"; ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; ASVC="${ASVC:-assetapp}"; APY="${APY:-/usr/bin/python3}"
OT="$ROOT/assetapp/ot_count.py"; BAK="$OT.bak_S1592_915d9972"; DB="${ASSETS_DB_LIVE:-$ROOT/assetapp/assets.db}"; DBK="$ROOT/assetapp/s1592_names_backup.json"
[ -f "$BAK" ] || { echo "!! no backup $BAK - nothing changed"; exit 1; }
\cp -p "$BAK" "$OT" && [ "$(md5sum "$OT" | cut -d' ' -f1)" = "915d99723dcc26dd1b08dd8a537b50bb" ] || { echo "!! the backup did not go back"; exit 1; }
[ -f "$DBK" ] && "$APY" -B "$KDIR/s1589_names.py" undo "$DB" "$DBK" && mv -f "$DBK" "$DBK.undone_$(date +%Y%m%d_%H%M%S)"
"$SYSTEMCTL" restart "$ASVC"
echo "S1592 UNDONE: ot_count.py 915d9972, the epidural fold put back, $ASVC restarted"
