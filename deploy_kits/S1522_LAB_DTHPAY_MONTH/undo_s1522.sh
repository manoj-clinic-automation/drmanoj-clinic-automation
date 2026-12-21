#!/bin/bash
# undo_s1522.sh -- lab_dthpay.py back to 05e81888 (S1521's), finance restarted. A statement saved by its month alone stays and opens; its month shows as "--" until a day is written.
FIN="${FIN:-/root/finance}"; LAB="${LAB:-/root/labdata}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
b="$FIN/lab_dthpay.py.bak_S1522_05e81888"
if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = 05e81888 ]; then cat "$b" > "$FIN/lab_dthpay.py" && echo "lab_dthpay.py back to $(md5sum "$FIN/lab_dthpay.py" | cut -c1-8)"; else echo "no S1522 backup of lab_dthpay.py - left as it is"; fi
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
