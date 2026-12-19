#!/bin/bash
# undo_s1491.sh -- the nine files back, the new one away, finance restarted. The marks made meanwhile stay in lab_bal (kinds mark, mark_x); nothing of before reads them.
FIN="${FIN:-/root/finance}"; LAB="${LAB:-/root/labdata}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
for x in "lab_door.py 6bfbd01b" "lab_owner.py 7aaf2cc6" "lab_staff.py 6ea3618e" "lab_send.py 360c4e90" "lab_journey_web.py f515e536" "lab_correct.py 0398e3f3" "lab_pay.py e4e23b0e" "lab_card.py a38a5e0c" "lab_bhawna_pages.py f3795c88"; do set -- $x
  b="$FIN/$1.bak_S1491_$2"
  if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = "$2" ]; then cat "$b" > "$FIN/$1" && echo "$1 back to $(md5sum "$FIN/$1" | cut -c1-8)"; else echo "no S1491 backup of $1 - left as it is"; fi; done
grep -q '"lab_disc"' "$FIN/lab_door.py" || rm -f "$FIN/lab_disc.py"
rm -f "$LAB"/cache/bk/*.pkl
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
