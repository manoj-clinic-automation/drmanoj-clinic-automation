#!/bin/bash
# undo_s1601.sh -- lab_labmate.py back to e1e5c2aa (S1598), finance restarted.
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
b="$FIN/lab_labmate.py.bak_S1601_e1e5c2aa"
if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = "e1e5c2aa" ]; then cat "$b" > "$FIN/lab_labmate.py" && echo "lab_labmate.py back to $(md5sum "$FIN/lab_labmate.py" | cut -c1-8)"; else echo "no S1601 backup of lab_labmate.py - left as it is"; fi
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
