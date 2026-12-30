#!/bin/bash
# undo_s1751.sh · kit S1751 · scanner_full.js back to 575af8d7, the scan app restarted. No data to undo.
set -u
AD="${ROOT:-/root}/assetapp"; A="$AD/scanner_full.js.bak_S1751_575af8d7"
[ -f "$A" ] || { echo "!! the backup is missing - nothing done"; exit 1; }
\cp -p "$A" "$AD/scanner_full.js"
${SYSTEMCTL:-systemctl} restart "${ASVC:-assetapp}"
echo "S1751 UNDONE: scanner_full.js $(md5sum "$AD/scanner_full.js" | cut -c1-8) (expected 575af8d7); the scan app restarted"
