#!/bin/bash
# undo_s1300.sh -- puts S1300_LAB_PACKAGES_SCREEN back: lab_masters_page.py (e2842196) from its backup; clinic-finance
# restarted. The kit writes no data (packages and sets he confirms or adds are his own answers, each with its own Undo).
set -u
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
B="$FIN/lab_masters_page.py.bak_S1300_e2842196"
if [ -f "$B" ]; then cp -p "$B" "$FIN/lab_masters_page.py" && echo "lab_masters_page.py put back ($(md5sum "$FIN/lab_masters_page.py" | cut -c1-8))"
else echo "!! no backup $B -- lab_masters_page.py left as it is"; fi
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
