#!/bin/bash
# undo_s1590.sh -- lab_labmate.py back to 9690b4f7 (S1587), finance restarted. lab_codes.py and lab_masters_now.py were not changed by S1590.
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
b="$FIN/lab_labmate.py.bak_S1590_9690b4f7"
if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = 9690b4f7 ]; then cat "$b" > "$FIN/lab_labmate.py" && echo "lab_labmate.py back to $(md5sum "$FIN/lab_labmate.py" | cut -c1-8)"; else echo "no S1590 backup of lab_labmate.py - left as it is"; fi
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
