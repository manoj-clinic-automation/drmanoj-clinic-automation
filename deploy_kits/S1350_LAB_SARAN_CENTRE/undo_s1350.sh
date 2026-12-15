#!/bin/bash
# undo_s1350.sh -- puts lab_door.py (7ee0d99a, S1348) back from its S1350 backup, removes lab_centre.py and restarts finance.
# Cash entries (lab_centre_pay) stay in lab.db; nothing reads them once lab_centre.py is gone.
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
b=$(ls -t "$FIN"/lab_door.py.bak_S1350_* 2>/dev/null | head -1)
if [ -n "$b" ]; then \cp -p "$b" "$FIN/lab_door.py" && echo "lab_door.py back to $(md5sum "$FIN/lab_door.py" | cut -c1-8)"; else echo "no S1350 backup of lab_door.py - left as it is"; fi
[ -e "$FIN/lab_centre.py" ] && rm -f "$FIN/lab_centre.py" && echo "lab_centre.py removed"
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
