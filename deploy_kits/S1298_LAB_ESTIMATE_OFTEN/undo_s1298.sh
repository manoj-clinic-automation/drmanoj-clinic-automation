#!/bin/bash
# undo_s1298.sh -- puts S1298_LAB_ESTIMATE_OFTEN back: lab_journey_web.py (5a19e9c0, S1297) from its backup;
# clinic-finance restarted. No data was written by this kit.
set -u
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
B="$FIN/lab_journey_web.py.bak_S1298_5a19e9c0"
if [ -f "$B" ]; then cp -p "$B" "$FIN/lab_journey_web.py" && echo "lab_journey_web.py put back ($(md5sum "$FIN/lab_journey_web.py" | cut -c1-8))"
else echo "!! no backup $B -- lab_journey_web.py left as it is"; fi
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
