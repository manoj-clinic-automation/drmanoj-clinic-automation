#!/bin/bash
# undo_s1342.sh -- puts lab_journey.py (316a5c42) and lab_journey_web.py (9323f660) back from their
# S1342 backups and restarts finance. The three lab_bal columns stay (empty or unread by the old files).
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
n=0
for f in lab_journey.py lab_journey_web.py; do
  b=$(ls -t "$FIN"/$f.bak_S1342_* 2>/dev/null | head -1)
  [ -n "$b" ] || { echo "no S1342 backup of $f - left as it is"; continue; }
  \cp -p "$b" "$FIN/$f" && echo "$f back to $(md5sum "$FIN/$f" | cut -c1-8)" && n=$((n+1))
done
[ "$n" -gt 0 ] || { echo "nothing to undo"; exit 1; }
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
