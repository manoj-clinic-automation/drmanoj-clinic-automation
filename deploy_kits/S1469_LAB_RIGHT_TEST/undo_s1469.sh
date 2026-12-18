#!/bin/bash
# undo_s1469.sh -- puts the seven files back and restarts the finance service. A test put right stays in lab_event and is not read by the older files.
FIN="${FIN:-/root/finance}"; LAB="${LAB:-/root/labdata}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
for x in "lab_one_exam.py 1598653c" "lab_journey.py 620921b5" "lab_journey_web.py b2da2363" "lab_bhawna_pages.py d29bff50" "lab_discharge.py 300b2dab" "lab_activity.py bc0827ea" "lab_tools.py 008a645b"; do set -- $x
  b="$FIN/$1.bak_S1469_$2"
  if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = "$2" ]; then cat "$b" > "$FIN/$1" && echo "$1 back to $(md5sum "$FIN/$1" | cut -c1-8)"; else echo "no S1469 backup of $1 - left as it is"; fi; done
rm -f "$LAB"/cache/bk/*.pkl
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
