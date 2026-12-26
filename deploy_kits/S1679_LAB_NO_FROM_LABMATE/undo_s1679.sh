#!/bin/bash
# undo_s1679.sh -- S1679_LAB_NO_FROM_LABMATE taken back: lab_door.py back to 6c0cc487, lab_missed_tap.py back to 5106c90d (S1666),
# lab_labno.py taken off, finance restarted. Its lab_event rows 'labno_other' stay (nothing reads them then).
# Quicker without a restart: touch /root/labdata/_off/LABNO_OFF (the form and the Save as before; today's box stays).
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
for p in lab_door.py:6c0cc487 lab_missed_tap.py:5106c90d; do x=${p%%:*}; m=${p#*:}; b="$FIN/$x.bak_S1679_$m"
  if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = "$m" ]; then cat "$b" > "$FIN/$x" && echo "$x back to $m"
  else echo "no S1679 backup of $x - left as it is ($(md5sum "$FIN/$x" | cut -c1-8))"; fi; done
if [ -f "$FIN/lab_labno.py" ]; then mv -f "$FIN/lab_labno.py" "$FIN/lab_labno.py.off_S1679" && chmod 600 "$FIN/lab_labno.py.off_S1679" \
  && echo "lab_labno.py taken off (kept as lab_labno.py.off_S1679)"; fi
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
