#!/bin/bash
# undo_s1614.sh -- lab_journey_web.py back to 82b7fe96, lab_bhawna_more.py to 1c9db1bd, finance restarted. The 8401 book stays in lab_book (it is true).
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
for x in "lab_journey_web.py 82b7fe96" "lab_bhawna_more.py 1c9db1bd"; do set -- $x; b="$FIN/$1.bak_S1614_$2"
  if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = "$2" ]; then cat "$b" > "$FIN/$1" && echo "$1 back to $2"; else echo "no S1614 backup of $1 - left as it is"; fi; done
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
