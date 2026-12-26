#!/bin/bash
# undo_s1656.sh · kit S1656 · stationery.py back to its S1651 bytes (66bd2598), the scan app restarted.
set -u
AD="${ROOT:-/root}/assetapp"; B="$AD/stationery.py.bak_S1656_66bd2598"
[ -f "$B" ] || { echo "!! no backup $B - nothing done"; exit 1; }
\cp -p "$B" "$AD/stationery.py"
find "$AD" -maxdepth 2 -name "stationery*.pyc" -delete 2>/dev/null
${SYSTEMCTL:-systemctl} restart "${ASVC:-assetapp}"
echo "S1656 UNDONE: stationery.py $(md5sum "$AD/stationery.py" | cut -c1-8) (expected 66bd2598); the scan app restarted"
