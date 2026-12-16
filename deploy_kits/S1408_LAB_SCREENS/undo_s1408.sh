#!/bin/bash
# undo_s1408.sh -- puts the ten lab files back from their S1408 backups, takes lab_look.py and lab_critical.py away, and
# restarts finance. The tables lab_critical / lab_critical_meta stay in lab.db (NK's own; nothing else reads them); the
# alerts the server closed by itself stay closed.
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
for p in "lab_activity.py a9bffba0" "lab_alerts.py 2b0daa4d" "lab_bhawna.py b0d604b6" "lab_collect.py 7e360819" "lab_journey.py 3dc5675d" "lab_journey_web.py 77575517" "lab_masters_page.py c56a5a6e" "lab_staff.py 3d70754b" "lab_staff_fast.py 9e28a85a" "lab_staff_push.py dd2bee0f"; do set -- $p
  b="$FIN/$1.bak_S1408_$2"
  if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = "$2" ]; then \cp -p "$b" "$FIN/$1" && echo "$1 back to $(md5sum "$FIN/$1" | cut -c1-8)"; else echo "no S1408 backup of $1 - left as it is ($(md5sum "$FIN/$1" | cut -c1-8))"; fi
done
rm -f "$FIN/lab_look.py" "$FIN/lab_critical.py"
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
