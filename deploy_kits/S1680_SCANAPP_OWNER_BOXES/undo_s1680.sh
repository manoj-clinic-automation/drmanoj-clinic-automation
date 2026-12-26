#!/bin/bash
# undo_s1680.sh · kit S1680 · switches.py back to its S1591 bytes (76e5721f), owner_boxes.py taken away, the scan app restarted.
set -u
AD="${ROOT:-/root}/assetapp"; B="$AD/switches.py.bak_S1680_76e5721f"
[ -f "$B" ] || { echo "!! no backup $B - nothing done"; exit 1; }
\cp -p "$B" "$AD/switches.py"; rm -f "$AD/owner_boxes.py"
find "$AD" -maxdepth 2 \( -name "switches*.pyc" -o -name "owner_boxes*.pyc" \) -delete 2>/dev/null
${SYSTEMCTL:-systemctl} restart "${ASVC:-assetapp}"
echo "S1680 UNDONE: switches.py $(md5sum "$AD/switches.py" | cut -c1-8) (expected 76e5721f), owner_boxes.py $( [ -e "$AD/owner_boxes.py" ] && echo 'still there' || echo gone); the scan app restarted"
