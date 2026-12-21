#!/bin/bash
# undo_s1529.sh -- lab_critical.py back to b6ce552d (before S1529), finance restarted. A row S1529 closed as re-numbered stays closed; a row it carried to a new number keeps that number (the old file reads it as it is).
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
b="$FIN/lab_critical.py.bak_S1529_b6ce552d"
if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = b6ce552d ]; then cat "$b" > "$FIN/lab_critical.py" && echo "lab_critical.py back to $(md5sum "$FIN/lab_critical.py" | cut -c1-8)"; else echo "no S1529 backup of lab_critical.py - left as it is"; fi
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
