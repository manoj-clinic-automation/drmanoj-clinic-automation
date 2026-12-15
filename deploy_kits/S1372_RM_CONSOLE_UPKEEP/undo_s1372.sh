#!/bin/bash
# undo_s1372.sh -- kit S1372 taken back: rm.py back to the backup the installer kept (only if the live file is still S1372's),
# the scan app restarted.
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"; ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; ASVC="${ASVC:-assetapp}"
LF="$ROOT/assetapp/rm.py"; I="$KDIR/install_S1372_RM_CONSOLE_UPKEEP.sh"
FROM=$(grep -m1 '^FROM=' "$I" | sed 's/^FROM="\([0-9a-f]*\)".*/\1/'); TO=$(grep -m1 '^FROM=' "$I" | sed 's/.*TO="\([0-9a-f]*\)".*/\1/')
if [ "$(md5sum "$LF" | cut -d' ' -f1)" = "$TO" ] && [ -f "$LF.bak_S1372_${FROM:0:8}" ]; then \cp -p "$LF.bak_S1372_${FROM:0:8}" "$LF" && echo "rm.py back to ${FROM:0:8}"
else echo "rm.py left as it is ($(md5sum "$LF" | cut -c1-8)): a later change, or already back"; fi
"$SYSTEMCTL" restart "$ASVC" && echo "UNDONE (scan app restarted)"
