#!/bin/bash
# undo_s1422.sh -- puts the three files back from their S1422 backups and restarts finance. The 'still with us' marks stay (the old files read only those of before the start).
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
for p in "lab_journey.py a34f8348" "lab_journey_web.py 4a19a0fa" "lab_bhawna.py 2a10e48b"; do set -- $p
  b="$FIN/$1.bak_S1422_$2"
  if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = "$2" ]; then \cp -p "$b" "$FIN/$1" && echo "$1 back to $(md5sum "$FIN/$1" | cut -c1-8)"; else echo "no S1422 backup of $1 - left as it is ($(md5sum "$FIN/$1" | cut -c1-8))"; fi
done
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
