#!/bin/bash
# undo_s1710.sh -- S1710_LAB_IPD_SERIES taken back: lab_door.py back to 7074d086, lab_ipdseq.py taken off, finance restarted.
# Quicker without a restart: touch /root/labdata/_off/IPDSEQ_OFF (the list and the new line go; the old line comes back).
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
b="$FIN/lab_door.py.bak_S1710_7074d086"
if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = 7074d086 ]; then cat "$b" > "$FIN/lab_door.py" && echo "lab_door.py back to 7074d086"
else echo "no S1710 backup of lab_door.py - left as it is ($(md5sum "$FIN/lab_door.py" | cut -c1-8))"; fi
if [ -f "$FIN/lab_ipdseq.py" ]; then mv -f "$FIN/lab_ipdseq.py" "$FIN/lab_ipdseq.py.off_S1710" && chmod 600 "$FIN/lab_ipdseq.py.off_S1710" \
  && echo "lab_ipdseq.py taken off (kept as lab_ipdseq.py.off_S1710)"; fi
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
