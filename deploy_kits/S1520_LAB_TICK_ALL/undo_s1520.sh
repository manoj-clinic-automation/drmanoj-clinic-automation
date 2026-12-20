#!/bin/bash
# undo_s1520.sh -- lab_month.py back to f2cf4a9f (S1518's), finance restarted. The taps (lab_month_line), the settings and the days kept on the disk stay: S1518 reads them all.
FIN="${FIN:-/root/finance}"; LAB="${LAB:-/root/labdata}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
b="$FIN/lab_month.py.bak_S1520_f2cf4a9f"
if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = f2cf4a9f ]; then cat "$b" > "$FIN/lab_month.py" && echo "lab_month.py back to $(md5sum "$FIN/lab_month.py" | cut -c1-8)"; else echo "no S1520 backup of lab_month.py - left as it is"; fi
rm -f "$LAB"/cache/bk/*.pkl
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
