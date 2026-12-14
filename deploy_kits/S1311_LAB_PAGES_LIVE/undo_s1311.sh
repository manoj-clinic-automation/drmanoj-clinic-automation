#!/bin/bash
# undo_s1311.sh -- puts S1311_LAB_PAGES_LIVE back: lab_collect.py (a7ef5f8f) from its backup; clinic-finance restarted.
set -u
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
B="$FIN/lab_collect.py.bak_S1311_a7ef5f8f"
if [ -f "$B" ]; then cp -p "$B" "$FIN/lab_collect.py" && echo "lab_collect.py put back ($(md5sum "$FIN/lab_collect.py" | cut -c1-8))"
else echo "!! no backup $B -- lab_collect.py left as it is"; fi
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
