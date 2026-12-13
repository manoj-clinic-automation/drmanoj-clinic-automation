#!/bin/bash
# undo_s1299.sh -- puts S1299_LAB_VERIFY_DISCOUNT back: lab_journey_web.py (5c4537e3) and lab_masters_page.py (e9b35159)
# from their backups; clinic-finance restarted. The kit writes no data (rates he confirms are his own decisions).
set -u
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
for p in "lab_journey_web.py 5c4537e3" "lab_masters_page.py e9b35159"; do set -- $p
  B="$FIN/$1.bak_S1299_$2"; if [ -f "$B" ]; then cp -p "$B" "$FIN/$1" && echo "$1 put back ($(md5sum "$FIN/$1" | cut -c1-8))"
  else echo "!! no backup $B -- $1 left as it is"; fi; done
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
