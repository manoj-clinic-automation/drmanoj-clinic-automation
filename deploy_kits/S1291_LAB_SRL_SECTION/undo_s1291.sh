#!/bin/bash
# undo_s1291.sh -- puts S1291_LAB_SRL_SECTION back: lab_journey.py (e3876b98) and lab_journey_web.py (8500bd70)
# from their backups; clinic-finance restarted. S1281, S1286 and S1288 stay.
set -u
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
for p in "lab_journey.py e3876b98" "lab_journey_web.py 8500bd70"; do set -- $p
  B="$FIN/$1.bak_S1291_$2"; if [ -f "$B" ]; then cp -p "$B" "$FIN/$1" && echo "$1 put back ($(md5sum "$FIN/$1" | cut -c1-8))"
  else echo "!! no backup $B -- $1 left as it is"; fi; done
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
