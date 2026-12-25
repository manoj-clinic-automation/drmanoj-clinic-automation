#!/bin/bash
# undo_s1617.sh -- lab_day_report.py back to 11c71f7b, lab_critical.py to d1dd6c1f, finance restarted. The 8401 book keeps 24-Dec (it is true).
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
for x in "lab_day_report.py 11c71f7b" "lab_critical.py d1dd6c1f"; do set -- $x; b="$FIN/$1.bak_S1617_$2"
  if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = "$2" ]; then cat "$b" > "$FIN/$1" && echo "$1 back to $2"; else echo "no S1617 backup of $1 - left as it is"; fi; done
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
