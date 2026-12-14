#!/bin/bash
# undo_s1341.sh -- puts lab_door.py (703205fd), lab_journey.py (e4e74ac2) and lab_journey_web.py (ca44beff) back from their
# S1341 backups and restarts finance. Nothing in any database was changed by S1341.
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
n=0
for f in lab_door.py lab_journey.py lab_journey_web.py; do
  b=$(ls -t "$FIN"/$f.bak_S1341_* 2>/dev/null | head -1)
  [ -n "$b" ] || { echo "no S1341 backup of $f - left as it is"; continue; }
  \cp -p "$b" "$FIN/$f" && echo "$f back to $(md5sum "$FIN/$f" | cut -c1-8)" && n=$((n+1))
done
[ "$n" -gt 0 ] || { echo "nothing to undo"; exit 1; }
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
