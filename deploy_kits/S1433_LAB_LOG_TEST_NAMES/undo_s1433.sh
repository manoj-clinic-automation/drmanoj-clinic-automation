#!/bin/bash
# undo_s1433.sh -- puts lab_journey.py and lab_activity.py back from their S1433 backups and restarts the service.
FIN="${FIN:-/root/finance}"; LAB="${LAB:-/root/labdata}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
for x in "lab_journey.py 63c9fafb" "lab_activity.py 9fcf07f5"; do set -- $x
  p="$FIN/$1"; b="$p.bak_S1433_$2"
  if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = "$2" ]; then cat "$b" > "$p" && echo "$1 back to $(md5sum "$p" | cut -c1-8)"; else echo "no S1433 backup of $1 - left as it is ($(md5sum "$p" | cut -c1-8))"; fi
done
rm -f "$LAB"/cache/bk/*.pkl
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
