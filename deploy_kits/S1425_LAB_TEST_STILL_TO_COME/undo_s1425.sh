#!/bin/bash
# undo_s1425.sh -- puts the two files back from their S1425 backups and restarts finance.
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
for p in "lab_journey.py 0fbe0ef0" "lab_journey_web.py fd19a4d4"; do set -- $p
  b="$FIN/$1.bak_S1425_$2"
  if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = "$2" ]; then \cp -p "$b" "$FIN/$1" && echo "$1 back to $(md5sum "$FIN/$1" | cut -c1-8)"; else echo "no S1425 backup of $1 - left as it is ($(md5sum "$FIN/$1" | cut -c1-8))"; fi
done
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
