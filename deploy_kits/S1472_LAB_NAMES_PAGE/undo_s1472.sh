#!/bin/bash
# undo_s1472.sh -- puts the eight files back, takes the new one away and restarts the finance service. No data is touched.
FIN="${FIN:-/root/finance}"; LAB="${LAB:-/root/labdata}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"; OK=1
for x in "lab_one_exam.py 113cd626" "lab_journey.py fecc1fe3" "lab_journey_web.py 39794925" "lab_bhawna.py be5fe277" "lab_bhawna_pages.py 48f323c8" "lab_activity.py 8c226e7a" "lab_master.py 83ab09ba" "lab_door.py 5f8ed7ca"; do set -- $x
  b="$FIN/$1.bak_S1472_$2"
  if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = "$2" ]; then cat "$b" > "$FIN/$1" && echo "$1 back to $(md5sum "$FIN/$1" | cut -c1-8)"; else echo "no S1472 backup of $1 - left as it is"; [ "$(md5sum "$FIN/$1" | cut -c1-8)" = "$2" ] || OK=0; fi; done
if [ "$OK" = 1 ]; then rm -f "$FIN/lab_names.py" && echo "lab_names.py removed"; else echo "lab_names.py stays: a file that uses it was not put back"; fi
rm -f "$LAB"/cache/bk/*.pkl
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
