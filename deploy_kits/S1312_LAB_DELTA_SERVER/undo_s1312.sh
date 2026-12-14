#!/bin/bash
# undo_s1312.sh -- puts S1312_LAB_DELTA_SERVER back: lab_door.py (f83a8e98) and lab_reader.py (e3a5c74d) from their
# backups; clinic-finance restarted. Updates already applied stay in lab.db (the next full copy confirms them).
set -u
FIN="${FIN:-/root/finance}"; LAB="${LAB:-/root/labdata}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
B="$FIN/lab_door.py.bak_S1312_f83a8e98"
if [ -f "$B" ]; then cp -p "$B" "$FIN/lab_door.py" && echo "lab_door.py put back ($(md5sum "$FIN/lab_door.py" | cut -c1-8))"
else echo "!! no backup $B -- lab_door.py left as it is"; fi
B="$LAB/lab_reader.py.bak_S1312_e3a5c74d"
if [ -f "$B" ]; then cp -p "$B" "$LAB/lab_reader.py" && echo "lab_reader.py put back ($(md5sum "$LAB/lab_reader.py" | cut -c1-8))"
else echo "!! no backup $B -- lab_reader.py left as it is"; fi
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
