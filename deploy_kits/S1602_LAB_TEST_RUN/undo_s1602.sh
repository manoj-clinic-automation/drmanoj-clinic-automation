#!/bin/bash
# undo_s1602.sh -- lab_report_check.py back to f6f4a3d0 (S1598), lab_door.py back to 70e81616 (S1595), lab_test_run.py moved aside, finance restarted.
# The table lab_test_sheet in lab.db is left as it is (nothing reads it without lab_test_run.py).
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
for x in "lab_report_check.py f6f4a3d0" "lab_door.py 70e81616"; do set -- $x; b="$FIN/$1.bak_S1602_$2"
  if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = "$2" ]; then cat "$b" > "$FIN/$1" && echo "$1 back to $(md5sum "$FIN/$1" | cut -c1-8)"; else echo "no S1602 backup of $1 - left as it is"; fi; done
if [ -f "$FIN/lab_test_run.py" ]; then mv -f "$FIN/lab_test_run.py" "$FIN/lab_test_run.py.removed_S1602_$(date +%Y%m%d_%H%M%S)" && echo "lab_test_run.py moved aside"; fi
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
