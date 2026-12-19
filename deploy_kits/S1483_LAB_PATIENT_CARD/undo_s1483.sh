#!/bin/bash
# undo_s1483.sh -- the three files back, the two new ones away, finance restarted. The numbers he typed stay in the settings; nothing else was written.
FIN="${FIN:-/root/finance}"; LAB="${LAB:-/root/labdata}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"; back=0
for x in "lab_door.py 013ee8d0" "lab_bhawna_pages.py 01bed939" "lab_slip.py 1dbdb03c"; do set -- $x
  b="$FIN/$1.bak_S1483_$2"
  if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = "$2" ]; then cat "$b" > "$FIN/$1" && echo "$1 back to $(md5sum "$FIN/$1" | cut -c1-8)"; else echo "no S1483 backup of $1 - left as it is"; fi; done
grep -q '"lab_call"' "$FIN/lab_door.py" || rm -f "$FIN/lab_call.py"
grep -q "import lab_card" "$FIN/lab_bhawna_pages.py" || rm -f "$FIN/lab_card.py"
rm -f "$LAB"/cache/bk/*.pkl
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
