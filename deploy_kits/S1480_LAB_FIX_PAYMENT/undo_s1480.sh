#!/bin/bash
# undo_s1480.sh -- puts the two files back and restarts the finance service. No data is touched: what was written off or taken out stays so.
FIN="${FIN:-/root/finance}"; LAB="${LAB:-/root/labdata}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
for x in "lab_payfix.py ff60ca28" "lab_tools.py 7a769322"; do set -- $x
  b="$FIN/$1.bak_S1480_$2"
  if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = "$2" ]; then cat "$b" > "$FIN/$1" && echo "$1 back to $(md5sum "$FIN/$1" | cut -c1-8)"; else echo "no S1480 backup of $1 - left as it is"; fi; done
rm -f "$LAB"/cache/bk/*.pkl
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
