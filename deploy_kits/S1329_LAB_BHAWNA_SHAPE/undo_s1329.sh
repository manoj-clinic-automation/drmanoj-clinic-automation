#!/bin/bash
# undo_s1329.sh -- puts lab_bhawna.py back to d755ef5f (S1322) from its backup and restarts finance.
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
b=$(ls -t "$FIN"/lab_bhawna.py.bak_S1329_* 2>/dev/null | head -1)
[ -n "$b" ] || { echo "no S1329 backup of lab_bhawna.py - nothing to undo"; exit 1; }
\cp -p "$b" "$FIN/lab_bhawna.py" && echo "lab_bhawna.py back to $(md5sum "$FIN/lab_bhawna.py" | cut -c1-8)"
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
