#!/bin/bash
# undo_s1696.sh -- S1696_LAB_DTH_BOOK taken back: lab_door.py back to 795f6a2c, lab_dthbook.py taken off, finance restarted.
# Quicker without a restart: touch /root/labdata/_off/DTHBOOK_OFF (the pages exactly as before).
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
b="$FIN/lab_door.py.bak_S1696_795f6a2c"
if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = 795f6a2c ]; then cat "$b" > "$FIN/lab_door.py" && echo "lab_door.py back to 795f6a2c"
else echo "no S1696 backup of lab_door.py - left as it is ($(md5sum "$FIN/lab_door.py" | cut -c1-8))"; fi
if [ -f "$FIN/lab_dthbook.py" ]; then mv -f "$FIN/lab_dthbook.py" "$FIN/lab_dthbook.py.off_S1696" && chmod 600 "$FIN/lab_dthbook.py.off_S1696" \
  && echo "lab_dthbook.py taken off (kept as lab_dthbook.py.off_S1696)"; fi
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
