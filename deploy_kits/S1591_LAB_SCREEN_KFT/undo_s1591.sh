#!/bin/bash
# undo_s1591.sh -- lab_labmate.py back to 46178ca3 (S1590) and lab_test_list.py back to a0e99c85, finance restarted.
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
for x in "lab_labmate.py 46178ca3" "lab_test_list.py a0e99c85"; do set -- $x; b="$FIN/$1.bak_S1591_$2"
  if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = "$2" ]; then cat "$b" > "$FIN/$1" && echo "$1 back to $(md5sum "$FIN/$1" | cut -c1-8)"; else echo "no S1591 backup of $1 - left as it is"; fi; done
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
