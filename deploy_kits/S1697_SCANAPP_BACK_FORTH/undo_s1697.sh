#!/bin/bash
# undo_s1697.sh · kit S1697 · portal_bar.py back to its S1347 bytes (7d622677), the scan app restarted. (His own pages keep the parent's
# Back / Home / Forward pill: that is the parent's home_frame through owner_boxes; its switch is /root/finance/_off/S1694.)
set -u
AD="${ROOT:-/root}/assetapp"; B="$AD/portal_bar.py.bak_S1697_7d622677"
[ -f "$B" ] || { echo "!! no backup $B - nothing done"; exit 1; }
\cp -p "$B" "$AD/portal_bar.py"
find "$AD" -maxdepth 2 -name "portal_bar*.pyc" -delete 2>/dev/null
${SYSTEMCTL:-systemctl} restart "${ASVC:-assetapp}"
echo "S1697 UNDONE: portal_bar.py $(md5sum "$AD/portal_bar.py" | cut -c1-8) (expected 7d622677); the scan app restarted"
