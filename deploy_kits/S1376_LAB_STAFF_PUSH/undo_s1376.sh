#!/bin/bash
# undo_s1376.sh -- puts lab_staff_fast.py (42660f66, S1368) back from its S1376 backup, removes lab_staff_push.py and the
# crontab's # S1376_LAB_STAFF_PUSH line, clears the card's kept copy (rebuilt by the S1368 cron), restarts finance.
# The push record (lab_staff_sent) stays in lab.db; nothing reads it once lab_staff_push.py is gone.
FIN="${FIN:-/root/finance}"; LAB="${LAB:-/root/labdata}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
CRON="${CRONTAB_CMD:-crontab}"
TAG="# S1376_LAB_STAFF_PUSH"
b=$(ls -t "$FIN"/lab_staff_fast.py.bak_S1376_* 2>/dev/null | head -1)
if [ -n "$b" ]; then \cp -p "$b" "$FIN/lab_staff_fast.py" && echo "lab_staff_fast.py back to $(md5sum "$FIN/lab_staff_fast.py" | cut -c1-8)"; else echo "no S1376 backup of lab_staff_fast.py - left as it is"; fi
[ -e "$FIN/lab_staff_push.py" ] && rm -f "$FIN/lab_staff_push.py" && echo "lab_staff_push.py removed"
rm -f "$LAB/cache/staff/core.json"
if $CRON -l 2>/dev/null | grep -qF "$TAG"; then $CRON -l 2>/dev/null | grep -vF "$TAG" > /tmp/s1376_cron_undo.txt && $CRON /tmp/s1376_cron_undo.txt && echo "cron line removed"; rm -f /tmp/s1376_cron_undo.txt; fi
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
