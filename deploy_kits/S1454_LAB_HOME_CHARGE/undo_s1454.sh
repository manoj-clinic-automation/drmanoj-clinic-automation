#!/bin/bash
# undo_s1454.sh -- puts the three changed files back as they were and restarts the finance service. No data is touched.
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
for x in "lab_journey.py 201f46af" "lab_journey_web.py 5ac3d9e2" "lab_bhawna_pages.py 23e7394f"; do set -- $x
  b="$FIN/$1.bak_S1454_$2"
  if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = "$2" ]; then cat "$b" > "$FIN/$1" && echo "$1 back to $(md5sum "$FIN/$1" | cut -c1-8)"; else echo "no S1454 backup of $1 - left as it is ($(md5sum "$FIN/$1" | cut -c1-8))"; fi; done
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
