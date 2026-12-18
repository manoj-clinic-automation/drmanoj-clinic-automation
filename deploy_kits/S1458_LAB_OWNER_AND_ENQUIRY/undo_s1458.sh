#!/bin/bash
# undo_s1458.sh -- puts lab_door.py, lab_send.py and the parent's portal.py back, takes lab_owner.py and lab_enquiry.py away, restarts the two services. No data is touched.
FIN="${FIN:-/root/finance}"; PD="${PD:-/root/portal}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"; PSVC="${PSVC:-clinic-portal}"
for x in "$FIN/lab_door.py b1dc8487" "$FIN/lab_send.py 68b30e11" "$PD/portal.py 4c601c2f"; do set -- $x
  b="$1.bak_S1458_$2"
  if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = "$2" ]; then cat "$b" > "$1" && echo "$(basename "$1") back to $(md5sum "$1" | cut -c1-8)"; else echo "no S1458 backup of $(basename "$1") - left as it is ($(md5sum "$1" | cut -c1-8))"; fi; done
[ "$(md5sum "$FIN/lab_door.py" | cut -c1-8)" = b1dc8487 ] && rm -f "$FIN/lab_owner.py" "$FIN/lab_enquiry.py" && echo "lab_owner.py and lab_enquiry.py taken away"
"$SYSTEMCTL" restart "$SVC" && "$SYSTEMCTL" restart "$PSVC" && echo "$SVC and $PSVC restarted"
