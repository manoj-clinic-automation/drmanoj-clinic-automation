#!/bin/bash
# undo_s1521.sh -- lab_door, lab_month, lab_discharge and lab_state_export back as S1520 had them, lab_dthpay.py aside, finance restarted. What was entered (dthpay_*) stays in lab.db, read by nobody.
FIN="${FIN:-/root/finance}"; LAB="${LAB:-/root/labdata}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
for p in "lab_door.py 2ec073eb" "lab_month.py 83bb3b80" "lab_discharge.py 5517c8f9" "lab_state_export.py b9746be7"; do set -- $p; d="$FIN"; [ "$1" = lab_state_export.py ] && d="$LAB"
  b="$d/$1.bak_S1521_$2"
  if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = "$2" ]; then cat "$b" > "$d/$1" && echo "$1 back to $(md5sum "$d/$1" | cut -c1-8)"; else echo "no S1521 backup of $1 - left as it is"; fi; done
[ -f "$FIN/lab_dthpay.py" ] && mv -f "$FIN/lab_dthpay.py" "$FIN/lab_dthpay.py.off_S1521" && echo "lab_dthpay.py set aside"
rm -f "$LAB"/cache/bk/*.pkl
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
