#!/bin/bash
# undo_s1260.sh -- kit S1260 taken back: its 12 number ranges and the Physio item (if unused) out of assets.db, stationery.py back to the
# backup the installer kept (only if the live file is still S1260's), the scan app restarted. The new 'state' column stays (harmless).
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"; ROOT="${ROOT:-/root}"; APY="${APY:-/usr/bin/python3}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; ASVC="${ASVC:-assetapp}"
ADB="${ADB:-$ROOT/assetapp/assets.db}"; LF="$ROOT/assetapp/stationery.py"
TO=$(grep -m1 '^FROM=' "$KDIR/install_S1260_STATIONERY_NUMBERS_LAB_SET_MONTHS.sh" | sed 's/.*TO="\([0-9a-f]*\)".*/\1/'); FROM=$(grep -m1 '^FROM=' "$KDIR/install_S1260_STATIONERY_NUMBERS_LAB_SET_MONTHS.sh" | sed 's/^FROM="\([0-9a-f]*\)".*/\1/')
(cd /tmp && "$APY" -B "$KDIR/step_s1260.py" "$ADB" undo | head -1)
if [ "$(md5sum "$LF" | cut -d' ' -f1)" = "$TO" ] && [ -f "$LF.bak_S1260_${FROM:0:8}" ]; then \cp -p "$LF.bak_S1260_${FROM:0:8}" "$LF" && echo "stationery.py back to ${FROM:0:8}"
else echo "stationery.py left as it is ($(md5sum "$LF" | cut -c1-8)): a later change, or already back"; fi
"$SYSTEMCTL" restart "$ASVC" && echo "UNDONE (scan app restarted)"
