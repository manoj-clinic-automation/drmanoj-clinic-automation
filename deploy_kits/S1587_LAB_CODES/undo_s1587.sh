#!/bin/bash
# undo_s1587.sh -- lab_labmate.py back to 04237abb and lab_masters_now.py back to 1903cf7a (S1574), lab_codes.py taken away (kept as lab_codes.py.undone_S1587),
# finance restarted. The five lm_code* tables stay in lab.db, unread (nothing else reads them); the cron line is S1574's and is not touched.
FIN="${FIN:-/root/finance}"; LAB="${LAB:-/root/labdata}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
for x in "$FIN/lab_labmate.py 04237abb" "$LAB/lab_masters_now.py 1903cf7a"; do set -- $x; b="$1.bak_S1587_$2"
  if [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = "$2" ]; then cat "$b" > "$1" && echo "$(basename "$1") back to $(md5sum "$1" | cut -c1-8)"; else echo "no S1587 backup of $(basename "$1") - left as it is"; fi; done
[ -f "$LAB/lab_codes.py" ] && mv -f "$LAB/lab_codes.py" "$LAB/lab_codes.py.undone_S1587" && echo "lab_codes.py taken away (kept as lab_codes.py.undone_S1587)"
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
