#!/bin/bash
# undo_s1471.sh -- puts the five files back and restarts the finance service. No data is touched.
FIN="${FIN:-/root/finance}"; LAB="${LAB:-/root/labdata}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
for x in "lab_one_exam.py feb2e286" "lab_journey.py 019d4085" "lab_journey_web.py 90036049" "lab_bhawna_pages.py 4f671b47" "lab_activity.py 0b16ed18"; do set -- $x
  b="$FIN/$1.bak_S1471_$2"
  if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = "$2" ]; then cat "$b" > "$FIN/$1" && echo "$1 back to $(md5sum "$FIN/$1" | cut -c1-8)"; else echo "no S1471 backup of $1 - left as it is"; fi; done
rm -f "$LAB"/cache/bk/*.pkl
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
