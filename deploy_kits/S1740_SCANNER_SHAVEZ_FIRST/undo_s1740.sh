#!/bin/bash
# undo_s1740.sh · kit S1740 · asset_register.py back to e70a68ac, switches.py to f8c7bf68, the scan app restarted. No data to undo.
set -u
AD="${ROOT:-/root}/assetapp"; A="$AD/asset_register.py.bak_S1740_e70a68ac"; S="$AD/switches.py.bak_S1740_f8c7bf68"
[ -f "$A" ] && [ -f "$S" ] || { echo "!! a backup is missing - nothing done"; exit 1; }
\cp -p "$A" "$AD/asset_register.py"; \cp -p "$S" "$AD/switches.py"
find "$AD" -maxdepth 2 \( -name "asset_register*.pyc" -o -name "switches*.pyc" \) -delete 2>/dev/null
${SYSTEMCTL:-systemctl} restart "${ASVC:-assetapp}"
echo "S1740 UNDONE: asset_register.py $(md5sum "$AD/asset_register.py" | cut -c1-8) (expected e70a68ac), switches.py $(md5sum "$AD/switches.py" | cut -c1-8) (expected f8c7bf68); the scan app restarted"
