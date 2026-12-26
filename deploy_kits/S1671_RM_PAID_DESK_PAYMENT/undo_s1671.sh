#!/bin/bash
# undo_s1671.sh · kit S1671 · every payment R&M wrote voided (kept on record), rm.py back to its bytes (8dad6c31), rm_pay.py out, the scan app restarted.
set -u
AD="${ROOT:-/root}/assetapp"; B="$AD/rm.py.bak_S1671_8dad6c31"; KDIR="$(cd "$(dirname "$0")" && pwd)"
[ -f "$B" ] || { echo "!! no backup $B - nothing done"; exit 1; }
(cd /tmp && "${APY:-/usr/bin/python3}" -W ignore -B "$KDIR/data_s1671.py" "$AD/assets.db" --app "$AD" --undo 2>&1 | grep "^S1671")
\cp -p "$B" "$AD/rm.py"; rm -f "$AD/rm_pay.py"
find "$AD" -maxdepth 2 \( -name "rm.*.pyc" -o -name "rm_pay*.pyc" \) -delete 2>/dev/null
${SYSTEMCTL:-systemctl} restart "${ASVC:-assetapp}"
echo "S1671 UNDONE: rm.py $(md5sum "$AD/rm.py" | cut -c1-8) (expected 8dad6c31), rm_pay.py $( [ -e "$AD/rm_pay.py" ] && echo present || echo gone); the scan app restarted"
