#!/bin/bash
# undo_s1421.sh -- puts the three files back from their S1421 backups and restarts finance. The 'still with us' marks stay (the old files read only those of before the start).
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
for p in "lab_journey.py ccd87f05" "lab_journey_web.py 68a865c6" "lab_bhawna.py d63024d4"; do set -- $p
  b="$FIN/$1.bak_S1421_$2"
  if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = "$2" ]; then \cp -p "$b" "$FIN/$1" && echo "$1 back to $(md5sum "$FIN/$1" | cut -c1-8)"; else echo "no S1421 backup of $1 - left as it is ($(md5sum "$FIN/$1" | cut -c1-8))"; fi
done
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
