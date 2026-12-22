#!/bin/bash
# undo_s1542.sh -- lab_register.py back to 097d41b9 (S1534), finance restarted. The answers and decisions stay in lab_answer; the old page does not read them. Nothing else was written by S1542.
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
b="$FIN/lab_register.py.bak_S1542_097d41b9"
if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = 097d41b9 ]; then cat "$b" > "$FIN/lab_register.py" && echo "lab_register.py back to $(md5sum "$FIN/lab_register.py" | cut -c1-8)"; else echo "no S1542 backup of lab_register.py - left as it is"; fi
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
