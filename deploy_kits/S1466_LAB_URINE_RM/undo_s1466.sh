#!/bin/bash
# undo_s1466.sh -- puts the seven files back, takes the new one away and restarts the finance service. No data is touched.
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"; OK=1
for x in "lab_test_list.py 2fc532c5" "lab_journey.py 76525474" "lab_activity.py d7d31afd" "lab_staff.py 8a26f7d6" "lab_discharge.py 7b1c5a63" "lab_tools.py a75b005a" "lab_send.py 54a8d575"; do set -- $x
  b="$FIN/$1.bak_S1466_$2"
  if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = "$2" ]; then cat "$b" > "$FIN/$1" && echo "$1 back to $(md5sum "$FIN/$1" | cut -c1-8)"; else echo "no S1466 backup of $1 - left as it is"; [ "$(md5sum "$FIN/$1" | cut -c1-8)" = "$2" ] || OK=0; fi; done
if [ "$OK" = 1 ]; then rm -f "$FIN/lab_one_exam.py" && echo "lab_one_exam.py removed"; else echo "lab_one_exam.py stays: a file that uses it was not put back"; fi
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
