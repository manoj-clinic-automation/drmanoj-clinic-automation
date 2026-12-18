#!/bin/bash
# undo_s1470.sh -- puts the three files back, takes the new one away and restarts the finance service. No data is touched.
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"; OK=1
for x in "lab_master.py d11ab995" "lab_owner.py 4926545d" "lab_door.py d13a7ba3"; do set -- $x
  b="$FIN/$1.bak_S1470_$2"
  if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = "$2" ]; then cat "$b" > "$FIN/$1" && echo "$1 back to $(md5sum "$FIN/$1" | cut -c1-8)"; else echo "no S1470 backup of $1 - left as it is"; [ "$(md5sum "$FIN/$1" | cut -c1-8)" = "$2" ] || OK=0; fi; done
if [ "$OK" = 1 ]; then rm -f "$FIN/lab_labmate.py" && echo "lab_labmate.py removed"; else echo "lab_labmate.py stays: a file that uses it was not put back"; fi
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
