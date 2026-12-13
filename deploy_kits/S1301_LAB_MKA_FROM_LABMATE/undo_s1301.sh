#!/bin/bash
# undo_s1301.sh -- puts S1301_LAB_MKA_FROM_LABMATE back: lab_masters_page.py (43cd643a) from its backup; clinic-finance
# restarted. Its one data row (A1 plus at Rs 3,200, his word) stays -- undone, if wanted, by the set's own Undo on the page.
set -u
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
B="$FIN/lab_masters_page.py.bak_S1301_43cd643a"
if [ -f "$B" ]; then cp -p "$B" "$FIN/lab_masters_page.py" && echo "lab_masters_page.py put back ($(md5sum "$FIN/lab_masters_page.py" | cut -c1-8))"
else echo "!! no backup $B -- lab_masters_page.py left as it is"; fi
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
