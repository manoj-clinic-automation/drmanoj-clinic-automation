#!/bin/bash
# undo_s1489.sh -- the three files back, finance restarted. Nothing was written.
FIN="${FIN:-/root/finance}"; LAB="${LAB:-/root/labdata}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
for x in "lab_bhawna_pages.py 72da2343" "lab_bhawna_more.py 3dc28049" "lab_owner.py 29819449"; do set -- $x
  b="$FIN/$1.bak_S1489_$2"
  if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = "$2" ]; then cat "$b" > "$FIN/$1" && echo "$1 back to $(md5sum "$FIN/$1" | cut -c1-8)"; else echo "no S1489 backup of $1 - left as it is"; fi; done
rm -f "$LAB"/cache/bk/*.pkl
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
