#!/bin/bash
# undo_s1534.sh -- lab_register.py back to 26c66151 (S1532), finance restarted. The answers and decisions stay in lab_answer; the old page does not read them. Nothing else was written by S1534.
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
b="$FIN/lab_register.py.bak_S1534_26c66151"
if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = 26c66151 ]; then cat "$b" > "$FIN/lab_register.py" && echo "lab_register.py back to $(md5sum "$FIN/lab_register.py" | cut -c1-8)"; else echo "no S1534 backup of lab_register.py - left as it is"; fi
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
