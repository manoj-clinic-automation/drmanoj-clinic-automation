#!/bin/bash
# undo_s1303.sh -- puts S1303_LAB_TAT_SOURCES back: lab_journey.py (b5fc85e3) from its backup; clinic-finance
# restarted. The kit writes no data.
set -u
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
B="$FIN/lab_journey.py.bak_S1303_b5fc85e3"
if [ -f "$B" ]; then cp -p "$B" "$FIN/lab_journey.py" && echo "lab_journey.py put back ($(md5sum "$FIN/lab_journey.py" | cut -c1-8))"
else echo "!! no backup $B -- lab_journey.py left as it is"; fi
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
