#!/bin/bash
# undo_s1738.sh · kit S1738 · scanner_full.js back to 2e0965e4, scanapp_home.py to f72c94bd, the scan app restarted. No data to undo.
set -u
AD="${ROOT:-/root}/assetapp"; A="$AD/scanner_full.js.bak_S1738_2e0965e4"; S="$AD/scanapp_home.py.bak_S1738_f72c94bd"
[ -f "$A" ] && [ -f "$S" ] || { echo "!! a backup is missing - nothing done"; exit 1; }
\cp -p "$A" "$AD/scanner_full.js"; \cp -p "$S" "$AD/scanapp_home.py"
find "$AD" -maxdepth 2 -name "scanapp_home*.pyc" -delete 2>/dev/null
${SYSTEMCTL:-systemctl} restart "${ASVC:-assetapp}"
echo "S1738 UNDONE: scanner_full.js $(md5sum "$AD/scanner_full.js" | cut -c1-8) (expected 2e0965e4), scanapp_home.py $(md5sum "$AD/scanapp_home.py" | cut -c1-8) (expected f72c94bd); the scan app restarted"
