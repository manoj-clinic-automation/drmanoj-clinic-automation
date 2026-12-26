#!/bin/bash
# undo_s1685.sh -- S1685_LAB_NEXT_NK_SLIP taken back: lab_door.py back to 685db69f, lab_slipnext.py taken off, finance restarted.
# Quicker without a restart: touch /root/labdata/_off/SLIPNEXT_OFF (the form exactly as before).
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
b="$FIN/lab_door.py.bak_S1685_685db69f"
if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = 685db69f ]; then cat "$b" > "$FIN/lab_door.py" && echo "lab_door.py back to 685db69f"
else echo "no S1685 backup of lab_door.py - left as it is ($(md5sum "$FIN/lab_door.py" | cut -c1-8))"; fi
if [ -f "$FIN/lab_slipnext.py" ]; then mv -f "$FIN/lab_slipnext.py" "$FIN/lab_slipnext.py.off_S1685" && chmod 600 "$FIN/lab_slipnext.py.off_S1685" \
  && echo "lab_slipnext.py taken off (kept as lab_slipnext.py.off_S1685)"; fi
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
