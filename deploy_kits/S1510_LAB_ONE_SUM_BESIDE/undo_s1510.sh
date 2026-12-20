#!/bin/bash
# undo_s1510.sh -- lab_disc.py back to 1e469eb3 and lab_staff_push.py back to c376e64d (before S1510), finance restarted. Nothing else was changed.
FIN="${FIN:-/root/finance}"; LAB="${LAB:-/root/labdata}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
for x in "lab_disc.py 1e469eb3" "lab_staff_push.py c376e64d"; do set -- $x
  b="$FIN/$1.bak_S1510_$2"
  if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = "$2" ]; then cat "$b" > "$FIN/$1" && echo "$1 back to $(md5sum "$FIN/$1" | cut -c1-8)"; else echo "no S1510 backup of $1 - left as it is"; fi; done
rm -f "$LAB"/cache/bk/*.pkl
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
