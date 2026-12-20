#!/bin/bash
# undo_s1513.sh -- lab_staff.py back to c02d4b36 and lab_bhawna_more.py back to 1028627b (before S1513), finance restarted. Nothing else was changed.
FIN="${FIN:-/root/finance}"; LAB="${LAB:-/root/labdata}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
for x in "lab_staff.py c02d4b36" "lab_bhawna_more.py 1028627b"; do set -- $x
  b="$FIN/$1.bak_S1513_$2"
  if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = "$2" ]; then cat "$b" > "$FIN/$1" && echo "$1 back to $(md5sum "$FIN/$1" | cut -c1-8)"; else echo "no S1513 backup of $1 - left as it is"; fi; done
rm -f "$LAB"/cache/bk/*.pkl
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
