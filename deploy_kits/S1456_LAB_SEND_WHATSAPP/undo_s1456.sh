#!/bin/bash
# undo_s1456.sh -- puts lab_door.py back, takes lab_send.py away and restarts the finance service. What was sent stays in the record (lab_send in lab.db).
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
b="$FIN/lab_door.py.bak_S1456_85cbad60"
if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = 85cbad60 ]; then cat "$b" > "$FIN/lab_door.py" && echo "lab_door.py back to $(md5sum "$FIN/lab_door.py" | cut -c1-8)"; else echo "no S1456 backup of lab_door.py - left as it is ($(md5sum "$FIN/lab_door.py" | cut -c1-8))"; fi
[ "$(md5sum "$FIN/lab_door.py" | cut -c1-8)" = 85cbad60 ] && rm -f "$FIN/lab_send.py" && echo "lab_send.py taken away"
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
