#!/bin/bash
# undo_s1619.sh -- lab_collect.py back to 1a309ff6, shavez_home.py (the parent's) to 283fd8eb, finance restarted. Entries already written 'on
# its way' stay (reception gives their Lab No. on arrival, as for any centre's entry).
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
for x in "lab_collect.py 1a309ff6" "shavez_home.py 283fd8eb"; do set -- $x; b="$FIN/$1.bak_S1619_$2"
  if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = "$2" ]; then cat "$b" > "$FIN/$1" && echo "$1 back to $2"; else echo "no S1619 backup of $1 - left as it is"; fi; done
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
