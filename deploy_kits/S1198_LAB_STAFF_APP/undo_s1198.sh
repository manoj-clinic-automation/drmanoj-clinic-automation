#!/bin/bash
# undo_s1198.sh -- lab_door.py back from its S1198 backup (S1194's a6e67c73: the lab staff app absent, the discharge
# page and every lab door as before); lab_staff.py and lab_logo.png moved aside (.removed_S1198); clinic-finance
# restarted (NORESTART=1 skips it). LEFT in place, harmless and unread once undone: lab.db's two tables lab_answer and
# lab_discharge (the staff's answers and stamp numbers -- kept, never deleted) and the finance settings lab.staff.*.
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
B="$FIN/lab_door.py.bak_S1198_a6e67c73"; [ -s "$B" ] && cp -p "$B" "$FIN/lab_door.py" && echo "lab_door.py put back (S1194)"
for f in lab_staff.py lab_logo.png; do [ -e "$FIN/$f" ] && mv -f "$FIN/$f" "$FIN/$f.removed_S1198" && echo "$f moved aside"; done
if [ "${NORESTART:-0}" != 1 ]; then "$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"; fi
echo "undo done"
