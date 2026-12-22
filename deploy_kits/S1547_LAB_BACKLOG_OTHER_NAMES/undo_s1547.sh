#!/bin/bash
# undo_s1547.sh -- lab_register.py back to 546eadff (S1545) and lab_correct.py to af3dcfad (the same), finance restarted. What was saved from the slips stays in lab_answer
# Nothing else was written by S1547.
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
for pr in "lab_register.py 546eadff" "lab_correct.py af3dcfad"; do set -- $pr; b="$FIN/$1.bak_S1547_$2"
  if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = "$2" ]; then cat "$b" > "$FIN/$1" && echo "$1 back to $(md5sum "$FIN/$1" | cut -c1-8)"; else echo "no S1547 backup of $1 - left as it is"; fi; done
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
