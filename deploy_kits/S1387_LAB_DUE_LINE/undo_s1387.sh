#!/bin/bash
# undo_s1387.sh -- puts lab_activity.py (d1d37bb0, S1363) back from its S1387 backup (a week of waiting lines again),
# removes lab_due.py (the console then shows its NK source as not readable, the other sources stand), restarts finance.
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
b=$(ls -t "$FIN"/lab_activity.py.bak_S1387_* 2>/dev/null | head -1)
if [ -n "$b" ]; then \cp -p "$b" "$FIN/lab_activity.py" && echo "lab_activity.py back to $(md5sum "$FIN/lab_activity.py" | cut -c1-8)"; else echo "no S1387 backup of lab_activity.py - left as it is"; fi
[ -e "$FIN/lab_due.py" ] && rm -f "$FIN/lab_due.py" && echo "lab_due.py removed"
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
