#!/bin/bash
# undo_s1398.sh -- puts lab_activity.py (8dec318a, S1395) and lab_door.py (35489ace, S1377) back from their S1398 backups and
# restarts finance. The index lm_activity_bill stays in lab.db: it changes no row and no answer, the old files only run faster.
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
for x in "lab_activity.py 8dec318a" "lab_door.py 35489ace"; do set -- $x
  b="$FIN/$1.bak_S1398_$2"
  if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = "$2" ]; then \cp -p "$b" "$FIN/$1" && echo "$1 back to $(md5sum "$FIN/$1" | cut -c1-8)"; else echo "no S1398 backup of $1 - left as it is"; fi; done
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
