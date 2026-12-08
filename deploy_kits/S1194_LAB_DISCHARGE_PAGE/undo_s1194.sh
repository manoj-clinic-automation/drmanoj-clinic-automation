#!/bin/bash
# undo_s1194.sh -- lab_door.py and lab_k2.py back from their S1194 backups; lab_discharge.py moved aside; clinic-finance
# restarted (NORESTART=1 skips it). Nothing in lab.db or finance.db was written by S1194, so nothing there to undo.
FIN="${FIN:-/root/finance}"; LAB="${LAB:-/root/labdata}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
T=$(date +%Y%m%d_%H%M%S)
B="$FIN/lab_door.py.bak_S1194_1410793e"; [ -s "$B" ] && cp -p "$B" "$FIN/lab_door.py" && echo "lab_door.py put back"
B="$LAB/lab_k2.py.bak_S1194_ed198133"; [ -s "$B" ] && cp -p "$B" "$LAB/lab_k2.py" && echo "lab_k2.py put back"
[ -e "$FIN/lab_discharge.py" ] && mv -f "$FIN/lab_discharge.py" "$FIN/lab_discharge.py.undone_$T" && echo "lab_discharge.py moved aside"
if [ "${NORESTART:-0}" != 1 ]; then "$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"; fi
echo "undo done"
