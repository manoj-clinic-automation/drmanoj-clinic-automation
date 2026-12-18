#!/bin/bash
# undo_s1443.sh -- puts the four files back from their S1443 backups, takes the new page file and its switch away, restarts the service.
FIN="${FIN:-/root/finance}"; LAB="${LAB:-/root/labdata}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
for x in "bhawna_home.py 9c65bf1c" "lab_door.py e5ca54c6" "lab_journey_web.py 943372a1" "lab_journey.py 391d6983"; do set -- $x
  p="$FIN/$1"; b="$p.bak_S1443_$2"
  if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = "$2" ]; then cat "$b" > "$p" && echo "$1 back to $(md5sum "$p" | cut -c1-8)"; else echo "no S1443 backup of $1 - left as it is ($(md5sum "$p" | cut -c1-8))"; fi
done
[ "$(md5sum "$FIN/lab_door.py" | cut -c1-8)" = e5ca54c6 ] && rm -f "$FIN/lab_bhawna_pages.py" && echo "lab_bhawna_pages.py taken away"
rm -f "$LAB/_on/BHAWNA_PAGES" "$LAB"/cache/bk/*.pkl
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
