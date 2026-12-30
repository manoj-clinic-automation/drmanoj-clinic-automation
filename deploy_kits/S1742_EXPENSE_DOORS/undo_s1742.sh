#!/bin/bash
# undo_s1742.sh · kit S1742 · asset_register.py back to 7e8d8589, expense_doors.py taken off, the scan app restarted. No data to undo.
set -u
AD="${ROOT:-/root}/assetapp"; A="$AD/asset_register.py.bak_S1742_7e8d8589"
[ -f "$A" ] || { echo "!! the backup is missing - nothing done"; exit 1; }
\cp -p "$A" "$AD/asset_register.py"; rm -f "$AD/expense_doors.py"
find "$AD" -maxdepth 2 \( -name "asset_register*.pyc" -o -name "expense_doors*.pyc" \) -delete 2>/dev/null
${SYSTEMCTL:-systemctl} restart "${ASVC:-assetapp}"
echo "S1742 UNDONE: asset_register.py $(md5sum "$AD/asset_register.py" | cut -c1-8) (expected 7e8d8589); the scan app restarted"
