#!/bin/bash
# undo_s1662.sh · kit S1662 · rm.py back to its S1613 bytes (b609989a), the scan app restarted.
set -u
AD="${ROOT:-/root}/assetapp"; B="$AD/rm.py.bak_S1662_b609989a"
[ -f "$B" ] || { echo "!! no backup $B - nothing done"; exit 1; }
\cp -p "$B" "$AD/rm.py"
find "$AD" -maxdepth 2 -name "rm*.pyc" -delete 2>/dev/null
${SYSTEMCTL:-systemctl} restart "${ASVC:-assetapp}"
echo "S1662 UNDONE: rm.py $(md5sum "$AD/rm.py" | cut -c1-8) (expected b609989a); the scan app restarted"
