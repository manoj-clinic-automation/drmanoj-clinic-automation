#!/bin/bash
# undo_s1554.sh -- finance_app.py, lab_door.py and lab_staff_push.py back to what S1554 found, its three new files taken away, finance restarted.
# The numbers reception gave stay in lab.db (lab_mob); no message goes any more.
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
for pr in "finance_app.py 952b7ec2" "lab_door.py d423ce2b" "lab_staff_push.py 4d6b6bb4"; do set -- $pr; b="$FIN/$1.bak_S1554_$2"
  if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = "$2" ]; then cat "$b" > "$FIN/$1" && echo "$1 back to $(md5sum "$FIN/$1" | cut -c1-8)"; else echo "no S1554 backup of $1 - left as it is"; fi; done
if grep -q lab_msg "$FIN/lab_door.py"; then echo "lab_door.py still reads lab_msg - the new files left"; else rm -f "$FIN/lab_msg.py" "$FIN/lab_msg_watch.py" "$FIN/lab_msg_macro.json"; echo "the three new files taken away"; fi
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
