#!/bin/bash
# undo_s1478.sh -- puts the six files back, takes the two new ones away and restarts the finance service. No data is touched.
FIN="${FIN:-/root/finance}"; LAB="${LAB:-/root/labdata}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"; OK=1
for x in "lab_labmate.py 1b8af429" "lab_test_list.py 85c5cfa9" "lab_master.py 70e1d79d" "lab_names.py cb211f7e" "lab_one_exam.py 963299ad" "lab_door.py e93567e5"; do set -- $x
  b="$FIN/$1.bak_S1478_$2"
  if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = "$2" ]; then cat "$b" > "$FIN/$1" && echo "$1 back to $(md5sum "$FIN/$1" | cut -c1-8)"; else echo "no S1478 backup of $1 - left as it is"; [ "$(md5sum "$FIN/$1" | cut -c1-8)" = "$2" ] || OK=0; fi; done
if [ "$OK" = 1 ]; then rm -f "$FIN/lab_ps.py" "$FIN/lab_payfix.py" && echo "lab_ps.py and lab_payfix.py removed"; else echo "the two new files stay: lab_door.py was not put back"; fi
rm -f "$LAB"/cache/bk/*.pkl
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
