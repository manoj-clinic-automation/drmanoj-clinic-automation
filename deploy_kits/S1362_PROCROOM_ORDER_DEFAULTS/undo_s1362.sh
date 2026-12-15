#!/bin/bash
# undo_s1362.sh -- kit S1362 taken back: procroom.py back to the backup the installer kept (only if the live file is still S1362's),
# the scan app restarted. The five S1362 tables and procroom.new_on stay (unread by the old file; a reinstall finds them as they were).
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"; ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; ASVC="${ASVC:-assetapp}"
LF="$ROOT/assetapp/procroom.py"; I="$KDIR/install_S1362_PROCROOM_ORDER_DEFAULTS.sh"
FROM=$(grep -m1 '^FROM=' "$I" | sed 's/^FROM="\([0-9a-f]*\)".*/\1/'); TO=$(grep -m1 '^FROM=' "$I" | sed 's/.*TO="\([0-9a-f]*\)".*/\1/')
if [ "$(md5sum "$LF" | cut -d' ' -f1)" = "$TO" ] && [ -f "$LF.bak_S1362_${FROM:0:8}" ]; then \cp -p "$LF.bak_S1362_${FROM:0:8}" "$LF" && echo "procroom.py back to ${FROM:0:8}"
else echo "procroom.py left as it is ($(md5sum "$LF" | cut -c1-8)): a later change, or already back"; fi
"$SYSTEMCTL" restart "$ASVC" && echo "UNDONE (scan app restarted)"
