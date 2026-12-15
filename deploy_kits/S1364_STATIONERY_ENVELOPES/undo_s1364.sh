#!/bin/bash
# undo_s1364.sh -- kit S1364 taken back: stationery.py back to the backup the installer kept (only if the live file is still S1364's),
# the scan app restarted. (Undo S1365 first if it is installed: its switch is registered by this file.)
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"; ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; ASVC="${ASVC:-assetapp}"
LF="$ROOT/assetapp/stationery.py"; I="$KDIR/install_S1364_STATIONERY_ENVELOPES.sh"
FROM=$(grep -m1 '^FROM=' "$I" | sed 's/^FROM="\([0-9a-f]*\)".*/\1/'); TO=$(grep -m1 '^FROM=' "$I" | sed 's/.*TO="\([0-9a-f]*\)".*/\1/')
if [ "$(md5sum "$LF" | cut -d' ' -f1)" = "$TO" ] && [ -f "$LF.bak_S1364_${FROM:0:8}" ]; then \cp -p "$LF.bak_S1364_${FROM:0:8}" "$LF" && echo "stationery.py back to ${FROM:0:8}"
else echo "stationery.py left as it is ($(md5sum "$LF" | cut -c1-8)): a later change, or already back"; fi
"$SYSTEMCTL" restart "$ASVC" && echo "UNDONE (scan app restarted)"
