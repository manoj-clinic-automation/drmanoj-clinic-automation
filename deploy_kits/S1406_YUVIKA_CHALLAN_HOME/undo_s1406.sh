#!/bin/bash
# undo_s1406.sh -- kit S1406 taken back: procroom.py back to the backup the installer kept (only if the live file is still S1406's),
# the scan app restarted.
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"; ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; ASVC="${ASVC:-assetapp}"
LF="$ROOT/assetapp/procroom.py"; I="$KDIR/install_S1406_YUVIKA_CHALLAN_HOME.sh"
FROM=$(grep -m1 '^FROM=' "$I" | sed 's/^FROM="\([0-9a-f]*\)".*/\1/'); TO=$(grep -m1 '^FROM=' "$I" | sed 's/.*TO="\([0-9a-f]*\)".*/\1/')
if [ "$(md5sum "$LF" | cut -d' ' -f1)" = "$TO" ] && [ -f "$LF.bak_S1406_${FROM:0:8}" ]; then \cp -p "$LF.bak_S1406_${FROM:0:8}" "$LF" && echo "procroom.py back to ${FROM:0:8}"
else echo "procroom.py left as it is ($(md5sum "$LF" | cut -c1-8)): a later change, or already back"; fi
"$SYSTEMCTL" restart "$ASVC" && echo "UNDONE (scan app restarted)"
