#!/bin/bash
# undo_s1611.sh -- lab_day_report.py back to the pin it had (ae04e381 S1608, or 6b7e5735 S1609), lab_staff_push.py back to 561f9df8, finance restarted.
# The table lab_day_send is left (the old files do not read it); reminders already rung stay rung.
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
for x in "lab_day_report.py 6b7e5735" "lab_day_report.py ae04e381" "lab_staff_push.py 561f9df8"; do set -- $x; b="$FIN/$1.bak_S1611_$2"
  if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = "$2" ]; then cat "$b" > "$FIN/$1" && echo "$1 back to $(md5sum "$FIN/$1" | cut -c1-8)"; fi; done
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
