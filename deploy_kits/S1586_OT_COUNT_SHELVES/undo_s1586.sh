#!/bin/bash
# undo_s1586.sh -- S1586_OT_COUNT_SHELVES: ot_count.py back to what it was before (S1584's ea6306b9 or S1585's 4e021da7) from its backup, the scan app restarted.
set -u
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; ASVC="${ASVC:-assetapp}"
OT="$ROOT/assetapp/ot_count.py"; BAK=""
for f in "$OT.bak_S1586_4e021da7" "$OT.bak_S1586_ea6306b9"; do [ -f "$f" ] && BAK="$f" && break; done
[ -n "$BAK" ] || { echo "!! no S1586 backup beside $OT - nothing changed"; exit 1; }
W=$(md5sum "$BAK" | cut -d' ' -f1)
\cp -p "$BAK" "$OT" && [ "$(md5sum "$OT" | cut -d' ' -f1)" = "$W" ] || { echo "!! the backup did not go back"; exit 1; }
"$SYSTEMCTL" restart "$ASVC"
echo "S1586 UNDONE: ot_count.py ${W:0:8}, $ASVC restarted"
