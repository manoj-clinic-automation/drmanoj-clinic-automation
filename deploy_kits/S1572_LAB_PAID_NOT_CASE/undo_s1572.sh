#!/bin/bash
# undo_s1572.sh -- lab_register.py back to 01d5fa75 (S1547), finance restarted. What was saved from the slips stays in lab_answer. Nothing else was written by S1572.
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
b="$FIN/lab_register.py.bak_S1572_01d5fa75"
if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = 01d5fa75 ]; then cat "$b" > "$FIN/lab_register.py" && echo "lab_register.py back to $(md5sum "$FIN/lab_register.py" | cut -c1-8)"; else echo "no S1572 backup of lab_register.py - left as it is"; fi
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
