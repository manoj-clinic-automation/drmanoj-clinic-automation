#!/bin/bash
# undo_s1668.sh · kit S1668 · asset_machine.py back to its S1654 bytes (2effeec5), the scan app restarted.
set -u
AD="${ROOT:-/root}/assetapp"; B="$AD/asset_machine.py.bak_S1668_2effeec5"
[ -f "$B" ] || { echo "!! no backup $B - nothing done"; exit 1; }
\cp -p "$B" "$AD/asset_machine.py"
find "$AD" -maxdepth 2 -name "asset_machine*.pyc" -delete 2>/dev/null
${SYSTEMCTL:-systemctl} restart "${ASVC:-assetapp}"
echo "S1668 UNDONE: asset_machine.py $(md5sum "$AD/asset_machine.py" | cut -c1-8) (expected 2effeec5); the scan app restarted"
