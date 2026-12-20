#!/bin/bash
# undo_s1517.sh -- lab_door.py back to a9686bea, lab_owner.py back to 1667c390, lab_month.py and the days it kept taken away, finance restarted. His settings (lab.month.*) stay.
FIN="${FIN:-/root/finance}"; LAB="${LAB:-/root/labdata}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
for x in "lab_door.py a9686bea" "lab_owner.py 1667c390"; do set -- $x
  b="$FIN/$1.bak_S1517_$2"
  if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = "$2" ]; then cat "$b" > "$FIN/$1" && echo "$1 back to $(md5sum "$FIN/$1" | cut -c1-8)"; else echo "no S1517 backup of $1 - left as it is"; fi; done
grep -q '"lab_month"' "$FIN/lab_door.py" || { rm -f "$FIN/lab_month.py" && echo "lab_month.py taken away"; }
rm -rf "$LAB/cache/month"; rm -f "$LAB"/cache/bk/*.pkl
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
