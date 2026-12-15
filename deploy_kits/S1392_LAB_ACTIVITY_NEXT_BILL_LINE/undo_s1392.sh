#!/bin/bash
# undo_s1392.sh -- puts lab_activity.py (45084826, S1391) back from its S1392 backup (the change read from any next line again), restarts finance.
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
b=$(ls -t "$FIN"/lab_activity.py.bak_S1392_* 2>/dev/null | head -1)
if [ -n "$b" ]; then \cp -p "$b" "$FIN/lab_activity.py" && echo "lab_activity.py back to $(md5sum "$FIN/lab_activity.py" | cut -c1-8)"; else echo "no S1392 backup of lab_activity.py - left as it is"; fi
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
