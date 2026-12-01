#!/bin/bash
# undo_s1056.sh -- kit S1056_KC_SHADOW: the crontab line # S1056_KC_SHADOW out; order_kc.py moved aside (order_kc.py.undone_S1056_<time>,
# never deleted). The tables order_kc_* and the kc.* settings stay -- nothing reads them without order_kc.py. Nothing else to put back:
# the kit changed no other file and restarted no service.
set -u
KIT="S1056_KC_SHADOW"; ROOT="${ROOT:-/root}"; CRONTAB="${CRONTAB:-crontab}"; TAG="# S1056_KC_SHADOW"
NEWF="$ROOT/finance/order_kc.py"; STAMP="$(date +%Y%m%d_%H%M%S)"; CT="${TMPW:-/tmp}/s1056_undo_$STAMP.cron"
"$CRONTAB" -l > "$CT" 2>/dev/null && [ -s "$CT" ] || { echo "!! root's crontab could not be read - STOP, nothing undone. Tell Claude."; exit 1; }
if grep -q -F -- "$TAG" "$CT"; then
  grep -v -F -- "$TAG" "$CT" > "$CT.want"
  [ "$(wc -l < "$CT.want")" = "$(( $(wc -l < "$CT") - $(grep -c -F -- "$TAG" "$CT") ))" ] || { echo "!! the crontab would lose another line - STOP. Tell Claude."; exit 1; }
  "$CRONTAB" - < "$CT.want" || { echo "!! the crontab could not be written - send a photo of this screen to Claude."; exit 1; }
fi
[ "$("$CRONTAB" -l 2>/dev/null | grep -c -F -- "$TAG")" = 0 ] || { echo "!! the crontab line is still there - send a photo of this screen to Claude."; exit 1; }
[ -f "$NEWF" ] && mv -f "$NEWF" "$NEWF.undone_S1056_$STAMP"
rm -f "$CT" "$CT.want"
echo "$KIT: UNDONE (the crontab line out; order_kc.py kept aside as order_kc.py.undone_S1056_$STAMP; nothing staff see was ever changed)"
