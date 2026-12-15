#!/bin/bash
# undo_s1365.sh -- kit S1365 taken back: the cron line out; xray_film.py back to the installer's backup (only if it is still S1365's);
# xray_order.py set aside (renamed, kept); the data step's two words out of Sanjeevni's lists; the finance app restarted.
# The tables xo_order / xo_alloc / xo_note stay (unread).
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"; ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; FSVC="${FSVC:-clinic-finance}"; CRON="${CRONTAB_CMD:-crontab}"
APY="${APY:-/usr/bin/python3}"; FDB="${FDB:-$ROOT/finance/finance.db}"; TAG="# S1365_XRAY_AUTO_ORDER"
I="$KDIR/install_S1365_XRAY_AUTO_ORDER.sh"; LF="$ROOT/finance/xray_film.py"; XO="$ROOT/finance/xray_order.py"
FROM=$(grep -m1 '^FROM=' "$I" | sed 's/^FROM="\([0-9a-f]*\)".*/\1/'); TO=$(grep -m1 '^FROM=' "$I" | sed 's/.*; TO="\([0-9a-f]*\)".*/\1/' | cut -c1-32)
T=$(mktemp); $CRON -l 2>/dev/null | grep -vF "$TAG" > "$T"; $CRON "$T"; rm -f "$T"; echo "cron line out"
if [ "$(md5sum "$LF" | cut -d' ' -f1)" = "$TO" ] && [ -f "$LF.bak_S1365_${FROM:0:8}" ]; then \cp -p "$LF.bak_S1365_${FROM:0:8}" "$LF" && echo "xray_film.py back to ${FROM:0:8}"
else echo "xray_film.py left as it is ($(md5sum "$LF" | cut -c1-8)): a later change, or already back"; fi
[ -e "$XO" ] && mv -f "$XO" "$XO.removed_S1365_$(date +%Y%m%d_%H%M%S)" && echo "xray_order.py set aside"
(cd /tmp && "$APY" -B "$KDIR/step_s1365.py" "$FDB" undo | head -1)
"$SYSTEMCTL" restart "$FSVC" && echo "UNDONE (finance restarted)"
