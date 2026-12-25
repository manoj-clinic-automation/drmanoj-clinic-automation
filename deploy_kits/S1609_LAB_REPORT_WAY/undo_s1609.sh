#!/bin/bash
# undo_s1609.sh -- lab_day_report.py back to ae04e381 (S1608), finance restarted.
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
b="$FIN/lab_day_report.py.bak_S1609_ae04e381"
if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = "ae04e381" ]; then cat "$b" > "$FIN/lab_day_report.py" && echo "lab_day_report.py back to $(md5sum "$FIN/lab_day_report.py" | cut -c1-8)"; else echo "no S1609 backup of lab_day_report.py - left as it is"; fi
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
