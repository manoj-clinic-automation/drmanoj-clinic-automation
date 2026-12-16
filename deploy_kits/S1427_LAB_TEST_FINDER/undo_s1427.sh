#!/bin/bash
# undo_s1427.sh -- puts the five files back from their S1427 backups, takes the new one away and restarts finance.
# (The setting lab.out.labs keeps Charak: the form before this kit reads it just the same.)
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
for p in "lab_bhawna.py 411642bf" "lab_door.py 4d37eb9a" "lab_journey.py fedb9e02" "lab_journey_web.py b21f1326" "lab_masters_page.py f12e0749"; do set -- $p
  b="$FIN/$1.bak_S1427_$2"
  if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = "$2" ]; then \cp -p "$b" "$FIN/$1" && echo "$1 back to $(md5sum "$FIN/$1" | cut -c1-8)"; else echo "no S1427 backup of $1 - left as it is ($(md5sum "$FIN/$1" | cut -c1-8))"; fi
done
grep -q lab_finder "$FIN/lab_door.py" || { rm -f "$FIN/lab_finder.py"; echo "lab_finder.py taken away"; }
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
