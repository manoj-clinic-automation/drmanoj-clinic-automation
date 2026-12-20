#!/bin/bash
# undo_s1518.sh -- lab_month.py back to ff979c26 (S1517's), finance restarted. The taps (lab_month_line) and the settings stay, read by nobody.
FIN="${FIN:-/root/finance}"; LAB="${LAB:-/root/labdata}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
b="$FIN/lab_month.py.bak_S1518_ff979c26"
if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = ff979c26 ]; then cat "$b" > "$FIN/lab_month.py" && echo "lab_month.py back to $(md5sum "$FIN/lab_month.py" | cut -c1-8)"; else echo "no S1518 backup of lab_month.py - left as it is"; fi
rm -rf "$LAB/cache/month"; rm -f "$LAB"/cache/bk/*.pkl
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
