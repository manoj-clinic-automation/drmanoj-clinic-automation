#!/bin/bash
# undo_s1459.sh -- puts lab_enquiry.py back as S1458 left it and restarts the finance service.
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
b="$FIN/lab_enquiry.py.bak_S1459_2c8230d7"
if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = 2c8230d7 ]; then cat "$b" > "$FIN/lab_enquiry.py" && echo "lab_enquiry.py back to $(md5sum "$FIN/lab_enquiry.py" | cut -c1-8)"; else echo "no S1459 backup of lab_enquiry.py - left as it is"; fi
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
