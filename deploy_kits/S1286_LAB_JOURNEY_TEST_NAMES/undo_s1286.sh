#!/bin/bash
# undo_s1286.sh -- puts S1286_LAB_JOURNEY_TEST_NAMES back: lab_journey.py (ccff7761) and lab_journey_web.py (b16c8137)
# from their backups; clinic-finance restarted. Install 1 (S1281) stays.
set -u
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
for p in "lab_journey.py ccff7761" "lab_journey_web.py b16c8137"; do set -- $p
  B="$FIN/$1.bak_S1286_$2"; if [ -f "$B" ]; then cp -p "$B" "$FIN/$1" && echo "$1 put back ($(md5sum "$FIN/$1" | cut -c1-8))"
  else echo "!! no backup $B -- $1 left as it is"; fi; done
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
