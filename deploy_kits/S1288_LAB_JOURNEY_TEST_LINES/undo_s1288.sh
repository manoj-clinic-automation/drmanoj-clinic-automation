#!/bin/bash
# undo_s1288.sh -- puts S1288_LAB_JOURNEY_TEST_LINES back: lab_journey.py (203a5270) and lab_journey_web.py (8500bd70)
# from their backups; clinic-finance restarted. S1281 and S1286 stay.
set -u
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
for p in "lab_journey.py 203a5270" "lab_journey_web.py 8500bd70"; do set -- $p
  B="$FIN/$1.bak_S1288_$2"; if [ -f "$B" ]; then cp -p "$B" "$FIN/$1" && echo "$1 put back ($(md5sum "$FIN/$1" | cut -c1-8))"
  else echo "!! no backup $B -- $1 left as it is"; fi; done
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
