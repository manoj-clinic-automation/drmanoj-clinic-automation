#!/bin/bash
# undo_s1772.sh · kit S1772 · asset_register.py back to 5a94a60a, ot_flow.py taken off, the scan app restarted. No data to undo.
set -u
AD="${ROOT:-/root}/assetapp"; A="$AD/asset_register.py.bak_S1772_5a94a60a"
[ -f "$A" ] || { echo "!! the backup is missing - nothing done"; exit 1; }
\cp -p "$A" "$AD/asset_register.py"; rm -f "$AD/ot_flow.py"
find "$AD" -maxdepth 2 \( -name "asset_register*.pyc" -o -name "ot_flow*.pyc" \) -delete 2>/dev/null
${SYSTEMCTL:-systemctl} restart "${ASVC:-assetapp}"
echo "S1772 UNDONE: asset_register.py $(md5sum "$AD/asset_register.py" | cut -c1-8) (expected 5a94a60a); the scan app restarted"
