#!/bin/bash
# undo_s1598.sh -- lab_labmate.py back to 48146e34 and lab_report_check.py back to 0930f9fd (both S1595), finance restarted.
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
for x in "lab_labmate.py 48146e34" "lab_report_check.py 0930f9fd"; do set -- $x; b="$FIN/$1.bak_S1598_$2"
  if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = "$2" ]; then cat "$b" > "$FIN/$1" && echo "$1 back to $(md5sum "$FIN/$1" | cut -c1-8)"; else echo "no S1598 backup of $1 - left as it is"; fi; done
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
