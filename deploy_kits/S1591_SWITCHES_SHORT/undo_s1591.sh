#!/bin/bash
# undo_s1591.sh -- S1591_SWITCHES_SHORT: switches.py back to de3b978b from its backup (the long card again), the scan app restarted.
set -u
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; ASVC="${ASVC:-assetapp}"
OT="$ROOT/assetapp/switches.py"; BAK="$OT.bak_S1591_de3b978b"
[ -f "$BAK" ] || { echo "!! no backup $BAK - nothing changed"; exit 1; }
\cp -p "$BAK" "$OT" && [ "$(md5sum "$OT" | cut -d' ' -f1)" = "de3b978b2aa693aca61f6c84738a0e1b" ] || { echo "!! the backup did not go back"; exit 1; }
"$SYSTEMCTL" restart "$ASVC"
echo "S1591 UNDONE: switches.py de3b978b, $ASVC restarted"
