#!/bin/bash
# undo_s1666.sh -- S1666_LAB_MISSED_ENTRY_TAP taken back: lab_door.py back to f83380a0, lab_missed_tap.py taken off, finance restarted.
# Nothing was written by it anywhere (it only reads lab.db). Quicker without a restart: touch /root/labdata/_off/MISSED_TAP_OFF.
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
b="$FIN/lab_door.py.bak_S1666_f83380a0"
if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = f83380a0 ]; then cat "$b" > "$FIN/lab_door.py" && echo "lab_door.py back to f83380a0"
else echo "no S1666 backup of lab_door.py - left as it is ($(md5sum "$FIN/lab_door.py" | cut -c1-8))"; fi
if [ -f "$FIN/lab_missed_tap.py" ]; then mv -f "$FIN/lab_missed_tap.py" "$FIN/lab_missed_tap.py.off_S1666" && chmod 600 "$FIN/lab_missed_tap.py.off_S1666" \
  && echo "lab_missed_tap.py taken off (kept as lab_missed_tap.py.off_S1666)"; fi
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
