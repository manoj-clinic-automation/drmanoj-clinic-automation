#!/bin/bash
# undo_s1262.sh -- kit S1262 taken back: the cron line out, renewals_one.py back to the installer's backup (only if the live file is still
# S1262's), the scan app restarted. The table renewal_wa stays (it only records what was sent).
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"; ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; ASVC="${ASVC:-assetapp}"; CRON="${CRONTAB_CMD:-crontab}"
LF="$ROOT/assetapp/renewals_one.py"; I="$KDIR/install_S1262_NAMIT_INSURANCE_WA.sh"
FROM=$(grep -m1 '^FROM=' "$I" | sed 's/^FROM="\([0-9a-f]*\)".*/\1/'); TO=$(grep -m1 '^FROM=' "$I" | sed 's/.*TO="\([0-9a-f]*\)".*/\1/')
T=$(mktemp); $CRON -l 2>/dev/null | grep -vF "# S1262_RENEWAL_WA" > "$T"; [ -s "$T" ] && $CRON "$T" && echo "the cron line taken out"; rm -f "$T"
if [ "$(md5sum "$LF" | cut -d' ' -f1)" = "$TO" ] && [ -f "$LF.bak_S1262_${FROM:0:8}" ]; then \cp -p "$LF.bak_S1262_${FROM:0:8}" "$LF" && echo "renewals_one.py back to ${FROM:0:8}"
else echo "renewals_one.py left as it is: a later change, or already back"; fi
"$SYSTEMCTL" restart "$ASVC" && echo "UNDONE (scan app restarted)"
