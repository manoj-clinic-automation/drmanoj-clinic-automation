#!/bin/bash
# undo_s1595.sh -- lab_labmate.py back to 5a06b4de (S1591), lab_door.py back to b419d693 (S1558), lab_report_check.py moved aside, finance restarted.
# The table lab_note_fix in lab.db is left as it is (nothing reads it without lab_report_check.py).
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
for x in "lab_labmate.py 5a06b4de" "lab_door.py b419d693"; do set -- $x; b="$FIN/$1.bak_S1595_$2"
  if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = "$2" ]; then cat "$b" > "$FIN/$1" && echo "$1 back to $(md5sum "$FIN/$1" | cut -c1-8)"; else echo "no S1595 backup of $1 - left as it is"; fi; done
if [ -f "$FIN/lab_report_check.py" ]; then mv -f "$FIN/lab_report_check.py" "$FIN/lab_report_check.py.removed_S1595_$(date +%Y%m%d_%H%M%S)" && echo "lab_report_check.py moved aside"; fi
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
