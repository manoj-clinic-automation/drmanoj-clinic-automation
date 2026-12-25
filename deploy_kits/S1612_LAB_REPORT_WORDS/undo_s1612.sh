#!/bin/bash
# undo_s1612.sh -- lab_day_report.py back to 581a6e9b (S1611), finance restarted.
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
b="$FIN/lab_day_report.py.bak_S1612_581a6e9b"
if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = "581a6e9b" ]; then cat "$b" > "$FIN/lab_day_report.py" && echo "lab_day_report.py back to 581a6e9b"; else echo "no S1612 backup - left as it is"; fi
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
