#!/bin/bash
# undo_s1302.sh -- puts S1302_LAB_ESTIMATE_BOOK back: lab_journey_web.py (8f58f8a0) from its backup; clinic-finance
# restarted. The table lab_booking (if any booking was made) stays in lab.db, read by nothing once the old file is back.
set -u
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
B="$FIN/lab_journey_web.py.bak_S1302_8f58f8a0"
if [ -f "$B" ]; then cp -p "$B" "$FIN/lab_journey_web.py" && echo "lab_journey_web.py put back ($(md5sum "$FIN/lab_journey_web.py" | cut -c1-8))"
else echo "!! no backup $B -- lab_journey_web.py left as it is"; fi
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
