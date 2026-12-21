#!/bin/bash
# undo_s1530.sh -- lab_owner.py back to 72df006f (before S1530), finance restarted. Nothing else was written by S1530.
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
b="$FIN/lab_owner.py.bak_S1530_72df006f"
if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = 72df006f ]; then cat "$b" > "$FIN/lab_owner.py" && echo "lab_owner.py back to $(md5sum "$FIN/lab_owner.py" | cut -c1-8)"; else echo "no S1530 backup of lab_owner.py - left as it is"; fi
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
