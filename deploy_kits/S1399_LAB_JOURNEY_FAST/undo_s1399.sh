#!/bin/bash
# undo_s1399.sh -- puts lab_journey.py (6d6dc31d, S1341) back from its S1399 backup and restarts finance. The small index
# test_master_asof stays in lab.db: it changes no row and no answer.
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
b="$FIN/lab_journey.py.bak_S1399_6d6dc31d"
if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = 6d6dc31d ]; then \cp -p "$b" "$FIN/lab_journey.py" && echo "lab_journey.py back to $(md5sum "$FIN/lab_journey.py" | cut -c1-8)"; else echo "no S1399 backup of lab_journey.py - left as it is"; fi
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
