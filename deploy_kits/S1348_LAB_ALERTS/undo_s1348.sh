#!/bin/bash
# undo_s1348.sh -- puts lab_door.py (bc784a18, S1341) back from its S1348 backup, removes lab_alerts.py and the crontab's
# # S1348_LAB_ALERTS_PUSH line, restarts finance. Her answers and the push marks (lab_offtime_review, lab_push_sent) stay
# in lab.db; nothing reads them once lab_alerts.py is gone.
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"; CRON="${CRONTAB_CMD:-crontab}"
TAG="# S1348_LAB_ALERTS_PUSH"
b=$(ls -t "$FIN"/lab_door.py.bak_S1348_* 2>/dev/null | head -1)
if [ -n "$b" ]; then \cp -p "$b" "$FIN/lab_door.py" && echo "lab_door.py back to $(md5sum "$FIN/lab_door.py" | cut -c1-8)"; else echo "no S1348 backup of lab_door.py - left as it is"; fi
[ -e "$FIN/lab_alerts.py" ] && rm -f "$FIN/lab_alerts.py" && echo "lab_alerts.py removed"
if $CRON -l 2>/dev/null | grep -qF "$TAG"; then $CRON -l 2>/dev/null | grep -vF "$TAG" > /tmp/s1348_cron_undo.txt && $CRON /tmp/s1348_cron_undo.txt && echo "cron line removed"; rm -f /tmp/s1348_cron_undo.txt; fi
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
