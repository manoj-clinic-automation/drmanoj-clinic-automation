#!/bin/bash
# undo_s1573.sh -- lab_labmate.py back to 82d83497 (S1478), finance restarted. Nothing else was written by S1573.
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
b="$FIN/lab_labmate.py.bak_S1573_82d83497"
if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = 82d83497 ]; then cat "$b" > "$FIN/lab_labmate.py" && echo "lab_labmate.py back to $(md5sum "$FIN/lab_labmate.py" | cut -c1-8)"; else echo "no S1573 backup of lab_labmate.py - left as it is"; fi
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
