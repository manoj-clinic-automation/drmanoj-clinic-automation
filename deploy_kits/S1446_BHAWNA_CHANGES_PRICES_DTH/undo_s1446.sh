#!/bin/bash
# undo_s1446.sh -- puts the four changed files back as S1445 left them, takes lab_bhawna_more.py away, restarts the service. What was saved on the pages stays in the record.
FIN="${FIN:-/root/finance}"; LAB="${LAB:-/root/labdata}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
for x in "lab_door.py aa152f82" "lab_bhawna_pages.py 75d6c1d5" "lab_master.py 5337f371" "lab_test_list.py d2559ceb"; do set -- $x
  p="$FIN/$1"; b="$p.bak_S1446_$2"
  if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = "$2" ]; then cat "$b" > "$p" && echo "$1 back to $(md5sum "$p" | cut -c1-8)"; else echo "no S1446 backup of $1 - left as it is ($(md5sum "$p" | cut -c1-8))"; fi; done
[ "$(md5sum "$FIN/lab_door.py" | cut -c1-8)" = aa152f82 ] && rm -f "$FIN/lab_bhawna_more.py" && echo "lab_bhawna_more.py taken away"
rm -f "$LAB"/cache/bk/*.pkl
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
