#!/bin/bash
# undo_s1487.sh -- the four files back, the new one away, finance restarted. The table lm_letter stays (nothing else reads it).
FIN="${FIN:-/root/finance}"; LAB="${LAB:-/root/labdata}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
for x in "$FIN/lab_door.py 1b3ef296" "$FIN/lab_card.py 048536f6" "$FIN/lab_correct.py 852a9e02" "$LAB/lab_reader.py de9d69b8"; do set -- $x
  b="$1.bak_S1487_$2"
  if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = "$2" ]; then cat "$b" > "$1" && echo "$(basename "$1") back to $(md5sum "$1" | cut -c1-8)"; else echo "no S1487 backup of $(basename "$1") - left as it is"; fi; done
grep -q '"lab_typed"' "$FIN/lab_door.py" || rm -f "$FIN/lab_typed.py"
rm -f "$LAB"/cache/bk/*.pkl
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
