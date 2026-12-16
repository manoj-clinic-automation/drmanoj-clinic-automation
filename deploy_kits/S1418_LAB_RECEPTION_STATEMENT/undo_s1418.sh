#!/bin/bash
# undo_s1418.sh -- puts the seven files back from their S1418 backups and restarts finance. The two new columns of staff_balance stay (the old files do not read them).
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
for p in "lab_journey.py ef40f856" "lab_journey_web.py 1d4bb64d" "lab_bhawna.py 949c9d44" "lab_activity.py e2b8ad5b" "lab_staff.py 8ea2e553" "lab_collect.py 506fd765" "staff_home.py 189974a6"; do set -- $p
  b="$FIN/$1.bak_S1418_$2"
  if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = "$2" ]; then \cp -p "$b" "$FIN/$1" && echo "$1 back to $(md5sum "$FIN/$1" | cut -c1-8)"; else echo "no S1418 backup of $1 - left as it is ($(md5sum "$FIN/$1" | cut -c1-8))"; fi
done
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
