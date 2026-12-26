#!/bin/bash
# undo_s1654.sh · kit S1654 · asset_machine.py back to 52d10586, the scan app restarted.
set -u
AD="${ROOT:-/root}/assetapp"; LF="$AD/asset_machine.py"; BAK="$LF.bak_S1654_52d10586"
[ -f "$BAK" ] || { echo "!! no backup $BAK - nothing done"; exit 1; }
\cp -p "$BAK" "$LF"; find "$AD" -maxdepth 2 -name "asset_machine*.pyc" -delete 2>/dev/null
${SYSTEMCTL:-systemctl} restart "${ASVC:-assetapp}"
echo "S1654 UNDONE: asset_machine.py $(md5sum "$LF" | cut -c1-8) (52d10586 expected); the scan app restarted"
