#!/bin/bash
# undo_s1484.sh -- the five files back, the new one away, finance restarted. Payments received and discounts authorised meanwhile stay in the lab's data (lab_bal), as any other payment does.
FIN="${FIN:-/root/finance}"; LAB="${LAB:-/root/labdata}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
for x in "lab_door.py 8976da5c" "lab_bhawna_pages.py 57d9dd8f" "lab_card.py 556772f4" "lab_payfix.py ffc706c0" "lab_owner.py b2001e76"; do set -- $x
  b="$FIN/$1.bak_S1484_$2"
  if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = "$2" ]; then cat "$b" > "$FIN/$1" && echo "$1 back to $(md5sum "$FIN/$1" | cut -c1-8)"; else echo "no S1484 backup of $1 - left as it is"; fi; done
grep -q '"lab_pay"' "$FIN/lab_door.py" || rm -f "$FIN/lab_pay.py"
rm -f "$LAB"/cache/bk/*.pkl
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
