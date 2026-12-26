#!/bin/bash
# undo_s1672.sh · kit S1672 · rm.py back to S1671's bytes (bf93c6e7), the scan app restarted. Jobs it made stay (each a person can void on its card).
set -u
AD="${ROOT:-/root}/assetapp"; B="$AD/rm.py.bak_S1672_bf93c6e7"
[ -f "$B" ] || { echo "!! no backup $B - nothing done"; exit 1; }
\cp -p "$B" "$AD/rm.py"
find "$AD" -maxdepth 2 -name "rm.*.pyc" -delete 2>/dev/null
${SYSTEMCTL:-systemctl} restart "${ASVC:-assetapp}"
echo "S1672 UNDONE: rm.py $(md5sum "$AD/rm.py" | cut -c1-8) (expected bf93c6e7); the scan app restarted"
