#!/bin/bash
# undo_s1371.sh -- kit S1371 taken back: stationery.py back to the backup the installer kept (only if the live file is still S1371's),
# the data step taken back ('Expense copy' its own item again, the seeded names off, his page as before), the scan app restarted. The issues keep their names (unread).
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"; ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; ASVC="${ASVC:-assetapp}"
LF="$ROOT/assetapp/stationery.py"; I="$KDIR/install_S1371_STATIONERY_ONE_PAGE.sh"
FROM=$(grep -m1 '^FROM=' "$I" | sed 's/^FROM="\([0-9a-f]*\)".*/\1/'); TO=$(grep -m1 '^FROM=' "$I" | sed 's/.*TO="\([0-9a-f]*\)".*/\1/')
APY="${APY:-/usr/bin/python3}"; ADB="${ADB:-$ROOT/assetapp/assets.db}"
(cd /tmp && "$APY" -B "$KDIR/step_s1371.py" "$ADB" undo --mod "$ROOT/assetapp" | tail -1)
if [ "$(md5sum "$LF" | cut -d' ' -f1)" = "$TO" ] && [ -f "$LF.bak_S1371_${FROM:0:8}" ]; then \cp -p "$LF.bak_S1371_${FROM:0:8}" "$LF" && echo "stationery.py back to ${FROM:0:8}"
else echo "stationery.py left as it is ($(md5sum "$LF" | cut -c1-8)): a later change, or already back"; fi
"$SYSTEMCTL" restart "$ASVC" && echo "UNDONE (scan app restarted)"
