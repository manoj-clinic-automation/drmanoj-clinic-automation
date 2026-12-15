#!/bin/bash
# undo_s1395.sh -- puts lab_activity.py (b8735d52, S1393) back from its S1395 backup (the one-line cards, no table, again), restarts finance.
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
b=$(ls -t "$FIN"/lab_activity.py.bak_S1395_* 2>/dev/null | head -1)
if [ -n "$b" ]; then \cp -p "$b" "$FIN/lab_activity.py" && echo "lab_activity.py back to $(md5sum "$FIN/lab_activity.py" | cut -c1-8)"; else echo "no S1395 backup of lab_activity.py - left as it is"; fi
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
