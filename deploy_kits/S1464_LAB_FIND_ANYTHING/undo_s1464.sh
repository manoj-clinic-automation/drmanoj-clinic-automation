#!/bin/bash
# undo_s1464.sh -- puts the five files back and restarts the finance service. No data is touched.
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
for x in "lab_journey_web.py 81cd1cc5" "lab_tools.py 799c5f44" "lab_home_rule.py ec29b241" "lab_enquiry.py 4f7ae20c" "lab_send.py ef348729"; do set -- $x
  b="$FIN/$1.bak_S1464_$2"
  if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = "$2" ]; then cat "$b" > "$FIN/$1" && echo "$1 back to $(md5sum "$FIN/$1" | cut -c1-8)"; else echo "no S1464 backup of $1 - left as it is"; fi; done
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
