#!/bin/bash
# undo_s1195.sh -- lab_discharge.py back from its S1195 backup (S1194's 468d10d1: codes shown in place of test names);
# clinic-finance restarted (NORESTART=1 skips it). S1195 writes no data anywhere.
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
B="$FIN/lab_discharge.py.bak_S1195_468d10d1"; [ -s "$B" ] && cp -p "$B" "$FIN/lab_discharge.py" && echo "lab_discharge.py put back (S1194)"
if [ "${NORESTART:-0}" != 1 ]; then "$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"; fi
echo "undo done"
