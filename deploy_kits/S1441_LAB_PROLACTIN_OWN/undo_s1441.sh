#!/bin/bash
# undo_s1441.sh -- puts lab_finder.py back from its S1441 backup and restarts the service.
FIN="${FIN:-/root/finance}"; LAB="${LAB:-/root/labdata}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
for x in "lab_finder.py 33944a30"; do set -- $x
  p="$FIN/$1"; b="$p.bak_S1441_$2"
  if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = "$2" ]; then cat "$b" > "$p" && echo "$1 back to $(md5sum "$p" | cut -c1-8)"; else echo "no S1441 backup of $1 - left as it is ($(md5sum "$p" | cut -c1-8))"; fi
done
rm -f "$LAB"/cache/bk/*.pkl
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
