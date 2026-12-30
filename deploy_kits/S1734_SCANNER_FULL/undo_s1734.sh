#!/bin/bash
# undo_s1734.sh · kit S1734 · asset_register.py back to 421aaeac, switches.py to 690fce30, scanner_full.js taken away, the scan app restarted.
# (Turning the two switches OFF is the quicker way back: every page is then byte for byte as before.) No data to undo.
set -u
AD="${ROOT:-/root}/assetapp"; A="$AD/asset_register.py.bak_S1734_421aaeac"; S="$AD/switches.py.bak_S1734_690fce30"
[ -f "$A" ] && [ -f "$S" ] || { echo "!! a backup is missing - nothing done"; exit 1; }
\cp -p "$A" "$AD/asset_register.py"; \cp -p "$S" "$AD/switches.py"; rm -f "$AD/scanner_full.js"
find "$AD" -maxdepth 2 \( -name "asset_register*.pyc" -o -name "switches*.pyc" \) -delete 2>/dev/null
${SYSTEMCTL:-systemctl} restart "${ASVC:-assetapp}"
echo "S1734 UNDONE: asset_register.py $(md5sum "$AD/asset_register.py" | cut -c1-8) (expected 421aaeac), switches.py $(md5sum "$AD/switches.py" | cut -c1-8) (expected 690fce30); the scan app restarted"
