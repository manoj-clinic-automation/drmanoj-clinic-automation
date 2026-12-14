#!/bin/bash
# undo_s1338.sh -- puts lab_bhawna.py (baca61f8) and lab_journey_web.py (3f60c193) back from their S1338 backups and
# restarts finance. The off-time rows (lab_event 'offtime') stay; the old files ignore them.
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
n=0
for f in lab_bhawna.py lab_journey_web.py; do
  b=$(ls -t "$FIN"/$f.bak_S1338_* 2>/dev/null | head -1)
  [ -n "$b" ] || { echo "no S1338 backup of $f - left as it is"; continue; }
  \cp -p "$b" "$FIN/$f" && echo "$f back to $(md5sum "$FIN/$f" | cut -c1-8)" && n=$((n+1))
done
[ "$n" -gt 0 ] || { echo "nothing to undo"; exit 1; }
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
