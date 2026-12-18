#!/bin/bash
# undo_s1474.sh -- puts lab_labmate.py back as S1473 had it and restarts the finance service. No data is touched.
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
b="$FIN/lab_labmate.py.bak_S1474_69333cc7"
if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = 69333cc7 ]; then cat "$b" > "$FIN/lab_labmate.py" && echo "lab_labmate.py back to $(md5sum "$FIN/lab_labmate.py" | cut -c1-8)"; else echo "no S1474 backup of lab_labmate.py - left as it is"; fi
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
