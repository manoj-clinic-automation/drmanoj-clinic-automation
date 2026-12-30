#!/bin/bash
# undo_s1749.sh · kit S1749 · asset_register.py back to 8da6674e, the scan app restarted. No data to undo.
set -u
AD="${ROOT:-/root}/assetapp"; A="$AD/asset_register.py.bak_S1749_8da6674e"
[ -f "$A" ] || { echo "!! the backup is missing - nothing done"; exit 1; }
\cp -p "$A" "$AD/asset_register.py"
find "$AD" -maxdepth 2 -name "asset_register*.pyc" -delete 2>/dev/null
${SYSTEMCTL:-systemctl} restart "${ASVC:-assetapp}"
echo "S1749 UNDONE: asset_register.py $(md5sum "$AD/asset_register.py" | cut -c1-8) (expected 8da6674e); the scan app restarted"
