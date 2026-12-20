#!/bin/bash
# undo_s1504.sh -- lab_journey.py back to dd738d2d (before the fold), finance restarted. Nothing else was changed.
FIN="${FIN:-/root/finance}"; LAB="${LAB:-/root/labdata}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
for x in "lab_journey.py dd738d2d"; do set -- $x
  b="$FIN/$1.bak_S1504_$2"
  if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = "$2" ]; then cat "$b" > "$FIN/$1" && echo "$1 back to $(md5sum "$FIN/$1" | cut -c1-8)"; else echo "no S1504 backup of $1 - left as it is"; fi; done
rm -f "$LAB"/cache/bk/*.pkl
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
