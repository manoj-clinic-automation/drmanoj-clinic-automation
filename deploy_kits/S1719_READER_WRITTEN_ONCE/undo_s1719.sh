#!/bin/bash
# undo_s1719.sh · kit S1719 · claude_reader.py back to its layered bytes (7cb4ede6), the scan app restarted. No data to undo.
set -u
AD="${ROOT:-/root}/assetapp"; B="$AD/claude_reader.py.bak_S1719_7cb4ede6"
[ -f "$B" ] || { echo "!! no backup $B - nothing done"; exit 1; }
\cp -p "$B" "$AD/claude_reader.py"
find "$AD" -maxdepth 2 -name "claude_reader*.pyc" -delete 2>/dev/null
${SYSTEMCTL:-systemctl} restart "${ASVC:-assetapp}"
echo "S1719 UNDONE: claude_reader.py $(md5sum "$AD/claude_reader.py" | cut -c1-8) (expected 7cb4ede6); the scan app restarted"
