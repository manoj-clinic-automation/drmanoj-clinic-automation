#!/bin/bash
# undo_s1779.sh · kit S1779 · asset_register.py back to 83c23b8c, the scan app restarted. No data to undo.
set -u
AD="${ROOT:-/root}/assetapp"; A="$AD/asset_register.py.bak_S1779_83c23b8c"
[ -f "$A" ] || { echo "!! the backup is missing - nothing done"; exit 1; }
\cp -p "$A" "$AD/asset_register.py"
find "$AD" -maxdepth 2 -name "asset_register*.pyc" -delete 2>/dev/null
${SYSTEMCTL:-systemctl} restart "${ASVC:-assetapp}"
echo "S1779 UNDONE: asset_register.py $(md5sum "$AD/asset_register.py" | cut -c1-8) (expected 83c23b8c); the scan app restarted"
