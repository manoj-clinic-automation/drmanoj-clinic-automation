#!/bin/bash
# undo_s1605.sh -- lab_journey.py back to dfcddb15 (S1604), lab_critical.py to 5a000c19, lab_bhawna_pages.py to 0fc17323, lab_door.py to 528dfa95 (S1602),
# lab_day_report.py moved aside, finance restarted. The tables lab_day_report / lab_day_report_meta in lab.db are left (nothing reads them without the file);
# the reminders already on reception's list close by themselves as before (the old matcher leaves them open: Seen closes them).
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
for x in "lab_journey.py dfcddb15" "lab_critical.py 5a000c19" "lab_bhawna_pages.py 0fc17323" "lab_door.py 528dfa95"; do set -- $x; b="$FIN/$1.bak_S1605_$2"
  if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = "$2" ]; then cat "$b" > "$FIN/$1" && echo "$1 back to $(md5sum "$FIN/$1" | cut -c1-8)"; else echo "no S1605 backup of $1 - left as it is"; fi; done
if [ -f "$FIN/lab_day_report.py" ]; then mv -f "$FIN/lab_day_report.py" "$FIN/lab_day_report.py.removed_S1605_$(date +%Y%m%d_%H%M%S)" && echo "lab_day_report.py moved aside"; fi
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
