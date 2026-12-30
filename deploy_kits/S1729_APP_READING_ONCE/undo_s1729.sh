#!/bin/bash
# undo_s1729.sh · kit S1729 · asset_register.py back to its layered bytes (9dbadafe), the scan app restarted. No data to undo.
set -u
AD="${ROOT:-/root}/assetapp"; B="$AD/asset_register.py.bak_S1729_9dbadafe"
[ -f "$B" ] || { echo "!! no backup $B - nothing done"; exit 1; }
\cp -p "$B" "$AD/asset_register.py"
find "$AD" -maxdepth 2 -name "asset_register*.pyc" -delete 2>/dev/null
${SYSTEMCTL:-systemctl} restart "${ASVC:-assetapp}"
echo "S1729 UNDONE: asset_register.py $(md5sum "$AD/asset_register.py" | cut -c1-8) (expected 9dbadafe); the scan app restarted"
