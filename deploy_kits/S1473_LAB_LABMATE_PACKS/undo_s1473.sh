#!/bin/bash
# undo_s1473.sh -- puts lab_labmate.py back as S1470 had it and restarts the finance service. No data is touched.
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
b="$FIN/lab_labmate.py.bak_S1473_a4355a65"
if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = a4355a65 ]; then cat "$b" > "$FIN/lab_labmate.py" && echo "lab_labmate.py back to $(md5sum "$FIN/lab_labmate.py" | cut -c1-8)"; else echo "no S1473 backup of lab_labmate.py - left as it is"; fi
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
