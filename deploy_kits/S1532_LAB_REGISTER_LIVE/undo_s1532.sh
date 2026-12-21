#!/bin/bash
# undo_s1532.sh -- lab_register.py back to 57f15662 (S1531), finance restarted. Nothing else was written by S1532.
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
b="$FIN/lab_register.py.bak_S1532_57f15662"
if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = 57f15662 ]; then cat "$b" > "$FIN/lab_register.py" && echo "lab_register.py back to $(md5sum "$FIN/lab_register.py" | cut -c1-8)"; else echo "no S1532 backup of lab_register.py - left as it is"; fi
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
