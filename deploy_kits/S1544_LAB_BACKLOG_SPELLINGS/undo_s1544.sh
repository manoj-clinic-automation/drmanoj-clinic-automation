#!/bin/bash
# undo_s1544.sh -- lab_register.py back to 0b0d27f0 (S1542), finance restarted. The answers and decisions stay in lab_answer; the old page does not read them. Nothing else was written by S1544.
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
b="$FIN/lab_register.py.bak_S1544_0b0d27f0"
if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = 0b0d27f0 ]; then cat "$b" > "$FIN/lab_register.py" && echo "lab_register.py back to $(md5sum "$FIN/lab_register.py" | cut -c1-8)"; else echo "no S1544 backup of lab_register.py - left as it is"; fi
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
