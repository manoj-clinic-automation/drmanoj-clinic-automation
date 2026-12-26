#!/bin/bash
# undo_s1667.sh · kit S1667 · the mails it set aside back to 'open', renewals_one.py back to its bytes (a5bc512f), the scan app restarted.
set -u
AD="${ROOT:-/root}/assetapp"; B="$AD/renewals_one.py.bak_S1667_a5bc512f"; KDIR="$(cd "$(dirname "$0")" && pwd)"
[ -f "$B" ] || { echo "!! no backup $B - nothing done"; exit 1; }
(cd /tmp && "${APY:-/usr/bin/python3}" -B "$KDIR/data_s1667.py" "$AD/assets.db" --undo)
\cp -p "$B" "$AD/renewals_one.py"
find "$AD" -maxdepth 2 -name "renewals_one*.pyc" -delete 2>/dev/null
${SYSTEMCTL:-systemctl} restart "${ASVC:-assetapp}"
echo "S1667 UNDONE: renewals_one.py $(md5sum "$AD/renewals_one.py" | cut -c1-8) (expected a5bc512f); the scan app restarted"
