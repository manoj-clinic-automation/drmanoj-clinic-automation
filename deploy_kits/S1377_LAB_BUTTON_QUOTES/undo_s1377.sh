#!/bin/bash
# undo_s1377.sh -- puts lab_door.py (1b7fa719, S1368) back from its S1377 backup, removes lab_html_fix.py, restarts
# finance. The OK / Not OK buttons are then dead again (the pages as before S1377).
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
b=$(ls -t "$FIN"/lab_door.py.bak_S1377_* 2>/dev/null | head -1)
if [ -n "$b" ]; then \cp -p "$b" "$FIN/lab_door.py" && echo "lab_door.py back to $(md5sum "$FIN/lab_door.py" | cut -c1-8)"; else echo "no S1377 backup of lab_door.py - left as it is"; fi
[ -e "$FIN/lab_html_fix.py" ] && rm -f "$FIN/lab_html_fix.py" && echo "lab_html_fix.py removed"
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
