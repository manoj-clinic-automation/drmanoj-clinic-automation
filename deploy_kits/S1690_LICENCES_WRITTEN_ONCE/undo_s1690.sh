#!/bin/bash
# undo_s1690.sh · kit S1690 · licences.py back to its layered bytes (399d505e), the scan app restarted. No data to undo.
set -u
AD="${ROOT:-/root}/assetapp"; B="$AD/licences.py.bak_S1690_399d505e"
[ -f "$B" ] || { echo "!! no backup $B - nothing done"; exit 1; }
\cp -p "$B" "$AD/licences.py"
find "$AD" -maxdepth 2 -name "licences*.pyc" -delete 2>/dev/null
${SYSTEMCTL:-systemctl} restart "${ASVC:-assetapp}"
echo "S1690 UNDONE: licences.py $(md5sum "$AD/licences.py" | cut -c1-8) (expected 399d505e); the scan app restarted"
