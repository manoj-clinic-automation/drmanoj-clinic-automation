#!/bin/bash
# undo_s1461.sh -- puts lab_journey_web.py and lab_bhawna_pages.py back and restarts the finance service. No data is touched.
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
for x in "lab_journey_web.py fb7e6deb" "lab_bhawna_pages.py 39e7ac70"; do set -- $x
  b="$FIN/$1.bak_S1461_$2"
  if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = "$2" ]; then cat "$b" > "$FIN/$1" && echo "$1 back to $(md5sum "$FIN/$1" | cut -c1-8)"; else echo "no S1461 backup of $1 - left as it is"; fi; done
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
