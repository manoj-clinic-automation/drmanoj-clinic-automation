#!/bin/bash
# undo_s1545.sh -- lab_register.py back to 09efb4e6 (S1544) and lab_correct.py to 407e29e4 (S1485), finance restarted. What was saved from the slips stays in lab_answer
# (the old page reads the final figure and the kind of it). Nothing else was written by S1545.
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
for pr in "lab_register.py 09efb4e6" "lab_correct.py 407e29e4"; do set -- $pr; b="$FIN/$1.bak_S1545_$2"
  if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = "$2" ]; then cat "$b" > "$FIN/$1" && echo "$1 back to $(md5sum "$FIN/$1" | cut -c1-8)"; else echo "no S1545 backup of $1 - left as it is"; fi; done
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
