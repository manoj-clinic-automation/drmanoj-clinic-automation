#!/bin/bash
# undo_s1608.sh -- lab_critical.py back to 1843c2c3 and lab_day_report.py to 8c8834c0 (as S1605 left them), finance restarted.
# The meta row 'sugar300_from' is left (the old file does not read it); a sugar opened at 300 - 400 stays on Dr Bhawna's list until she approves it.
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
for x in "lab_critical.py 1843c2c3" "lab_day_report.py 8c8834c0"; do set -- $x; b="$FIN/$1.bak_S1608_$2"
  if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = "$2" ]; then cat "$b" > "$FIN/$1" && echo "$1 back to $(md5sum "$FIN/$1" | cut -c1-8)"; else echo "no S1608 backup of $1 - left as it is"; fi; done
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
