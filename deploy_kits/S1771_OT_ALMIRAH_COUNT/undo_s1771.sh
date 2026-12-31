#!/bin/bash
# undo_s1771.sh · kit S1771 · ot_count.py back to ec4afe6d, the scan app restarted. No data to undo.
set -u
AD="${ROOT:-/root}/assetapp"; A="$AD/ot_count.py.bak_S1771_ec4afe6d"
[ -f "$A" ] || { echo "!! the backup is missing - nothing done"; exit 1; }
\cp -p "$A" "$AD/ot_count.py"
find "$AD" -maxdepth 2 -name "ot_count*.pyc" -delete 2>/dev/null
${SYSTEMCTL:-systemctl} restart "${ASVC:-assetapp}"
echo "S1771 UNDONE: ot_count.py $(md5sum "$AD/ot_count.py" | cut -c1-8) (expected ec4afe6d); the scan app restarted"
