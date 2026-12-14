#!/bin/bash
# undo_s1343.sh -- puts lab_journey_web.py (45e3b321, S1342) back from its S1343 backup and restarts finance. Nothing else changed.
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
b=$(ls -t "$FIN"/lab_journey_web.py.bak_S1343_* 2>/dev/null | head -1)
[ -n "$b" ] || { echo "no S1343 backup - nothing to undo"; exit 1; }
\cp -p "$b" "$FIN/lab_journey_web.py" && echo "lab_journey_web.py back to $(md5sum "$FIN/lab_journey_web.py" | cut -c1-8)"
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
