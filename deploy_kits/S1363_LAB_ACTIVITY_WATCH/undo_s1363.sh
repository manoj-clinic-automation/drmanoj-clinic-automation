#!/bin/bash
# undo_s1363.sh -- puts lab_door.py (0371f0ac, S1351) back from its S1363 backup, removes lab_activity.py and the crontab's
# # S1363_LAB_ACTIVITY_PUSH line, restarts finance. The marks and the push record (lab_act_mark, lab_act_sent) stay in
# lab.db; nothing reads them once lab_activity.py is gone. Labmate's log (lm_activity) is the reader's and is untouched.
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"; CRON="${CRONTAB_CMD:-crontab}"
TAG="# S1363_LAB_ACTIVITY_PUSH"
b=$(ls -t "$FIN"/lab_door.py.bak_S1363_* 2>/dev/null | head -1)
if [ -n "$b" ]; then \cp -p "$b" "$FIN/lab_door.py" && echo "lab_door.py back to $(md5sum "$FIN/lab_door.py" | cut -c1-8)"; else echo "no S1363 backup of lab_door.py - left as it is"; fi
[ -e "$FIN/lab_activity.py" ] && rm -f "$FIN/lab_activity.py" && echo "lab_activity.py removed"
if $CRON -l 2>/dev/null | grep -qF "$TAG"; then $CRON -l 2>/dev/null | grep -vF "$TAG" > /tmp/s1363_cron_undo.txt && $CRON /tmp/s1363_cron_undo.txt && echo "cron line removed"; rm -f /tmp/s1363_cron_undo.txt; fi
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
