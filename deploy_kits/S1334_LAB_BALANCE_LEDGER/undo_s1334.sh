#!/bin/bash
# undo_s1334.sh -- puts lab_journey.py (9e6f7f54), lab_journey_web.py (b1cb7646) and lab_bhawna.py (fc9a4e48) back from
# their S1334 backups and restarts finance. The table lab_bal stays (unused by the old files).
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
n=0
for f in lab_journey.py lab_journey_web.py lab_bhawna.py; do
  b=$(ls -t "$FIN"/$f.bak_S1334_* 2>/dev/null | head -1)
  [ -n "$b" ] || { echo "no S1334 backup of $f - left as it is"; continue; }
  \cp -p "$b" "$FIN/$f" && echo "$f back to $(md5sum "$FIN/$f" | cut -c1-8)" && n=$((n+1))
done
[ "$n" -gt 0 ] || { echo "nothing to undo"; exit 1; }
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
