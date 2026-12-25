#!/bin/bash
# undo_s1604.sh -- lab_collect.py back to 66256b5c, lab_journey.py to ed9f2d73, lab_journey_web.py to 286ae6c5, lab_card.py to f74a08e9 (as S1602 left them), finance restarted.
# A staff entry the new rule joined to its bill stays joined (state 'arrived', its bkey) -- that is the truth of it; nothing else was written.
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
for x in "lab_collect.py 66256b5c" "lab_journey.py ed9f2d73" "lab_journey_web.py 286ae6c5" "lab_card.py f74a08e9"; do set -- $x; b="$FIN/$1.bak_S1604_$2"
  if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = "$2" ]; then cat "$b" > "$FIN/$1" && echo "$1 back to $(md5sum "$FIN/$1" | cut -c1-8)"; else echo "no S1604 backup of $1 - left as it is"; fi; done
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
