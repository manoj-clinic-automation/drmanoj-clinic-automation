#!/bin/bash
# undo_s1677.sh · kit S1677 · procroom.py back to its S1410 bytes (5e33f6c1), the scan app restarted.
set -u
AD="${ROOT:-/root}/assetapp"; B="$AD/procroom.py.bak_S1677_5e33f6c1"
[ -f "$B" ] || { echo "!! no backup $B - nothing done"; exit 1; }
\cp -p "$B" "$AD/procroom.py"
find "$AD" -maxdepth 2 -name "procroom*.pyc" -delete 2>/dev/null
${SYSTEMCTL:-systemctl} restart "${ASVC:-assetapp}"
echo "S1677 UNDONE: procroom.py $(md5sum "$AD/procroom.py" | cut -c1-8) (expected 5e33f6c1); the scan app restarted"
