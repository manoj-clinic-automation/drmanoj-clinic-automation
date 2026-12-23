#!/bin/bash
# undo_s1571.sh -- S1571_OTHERDOC_READ: the crontab line out, asset_register.py back to 172539ef from its backup, otherdoc_read.py moved
# aside, the scan app restarted. The table otherdoc_gate stays (nothing reads it without the block). Papers already read and moved keep
# their reading; a move is undone, if ever wanted, by the paper's own lane button.
set -u
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; ASVC="${ASVC:-assetapp}"; CRONTAB="${CRONTAB:-crontab}"
AR="$ROOT/assetapp/asset_register.py"; BAK="$AR.bak_S1571_172539ef"; OD="$ROOT/assetapp/otherdoc_read.py"
[ -f "$BAK" ] || { echo "!! no backup $BAK - nothing changed"; exit 1; }
T="$(mktemp)"; "$CRONTAB" -l 2>/dev/null | grep -vF "# S1571_OTHERDOC_READ" > "$T"; "$CRONTAB" - < "$T"; rm -f "$T"
\cp -p "$BAK" "$AR" && [ "$(md5sum "$AR" | cut -d' ' -f1)" = "172539effc678b03bf9e943aac35c2dd" ] || { echo "!! the backup did not go back"; exit 1; }
[ -f "$OD" ] && mv -f "$OD" "$OD.undone_$(date +%Y%m%d_%H%M%S)"
"$SYSTEMCTL" restart "$ASVC"
echo "S1571 UNDONE: the crontab line out, asset_register.py 172539ef, otherdoc_read.py moved aside, $ASVC restarted"
