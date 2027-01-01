#!/bin/bash
# undo_s1793.sh -- scanner_widget.js back to b936f0f3, asset_register.py back to ebc82b11, the scan app restarted. No data to undo.
set -u
AD="${ROOT:-/root}/assetapp"
for x in scanner_widget.js:b936f0f3 asset_register.py:ebc82b11; do f="${x%%:*}"; b="$AD/$f.bak_S1793_${x##*:}"; [ -f "$b" ] || { echo "no backup of $f"; continue; }
  \cp -p "$b" "$AD/$f"; echo "$f $(md5sum "$AD/$f" | cut -c1-8) (expected ${x##*:})"; done
find "$AD" -maxdepth 2 -name "asset_register*.pyc" -delete 2>/dev/null
"${SYSTEMCTL:-systemctl}" restart "${ASVC:-assetapp}"; echo "S1793 UNDONE"
