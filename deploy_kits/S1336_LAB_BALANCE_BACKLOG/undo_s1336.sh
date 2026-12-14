#!/bin/bash
# undo_s1336.sh -- puts lab_journey.py (0453461f) and lab_journey_web.py (2afbd141) back from their S1336 backups and
# restarts finance. lab.backlog.logins and the backlog's decisions (lab_bal, lab_event rows) stay; the S1334 files ignore them.
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
n=0
for f in lab_journey.py lab_journey_web.py; do
  b=$(ls -t "$FIN"/$f.bak_S1336_* 2>/dev/null | head -1)
  [ -n "$b" ] || { echo "no S1336 backup of $f - left as it is"; continue; }
  \cp -p "$b" "$FIN/$f" && echo "$f back to $(md5sum "$FIN/$f" | cut -c1-8)" && n=$((n+1))
done
[ "$n" -gt 0 ] || { echo "nothing to undo"; exit 1; }
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
