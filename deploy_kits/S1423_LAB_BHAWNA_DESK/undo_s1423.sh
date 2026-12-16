#!/bin/bash
# undo_s1423.sh -- puts the four files back from their S1423 backups and restarts finance.
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
for p in "lab_journey.py 627b34f5" "lab_journey_web.py fd6ff510" "lab_bhawna.py 67bd5885" "lab_critical.py 45fba71f"; do set -- $p
  b="$FIN/$1.bak_S1423_$2"
  if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = "$2" ]; then \cp -p "$b" "$FIN/$1" && echo "$1 back to $(md5sum "$FIN/$1" | cut -c1-8)"; else echo "no S1423 backup of $1 - left as it is ($(md5sum "$FIN/$1" | cut -c1-8))"; fi
done
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
