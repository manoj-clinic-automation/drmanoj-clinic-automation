#!/bin/bash
# undo_s1723.sh -- S1723_LAB_COSTS_IN_FORCE taken back: its cost rows marked undone (the costs before are in force again; costs he typed stay), lab_master.py 589650eb and
# lab_test_costs.py 9b1aaa8b back, finance restarted, the closed months frozen again. lab.db's own backup (lab.db.bak_S1723_*) is not touched.
KDIR="$(cd "$(dirname "$0")" && pwd)"
FIN="${FIN:-/root/finance}"; LAB="${LAB:-/root/labdata}"; FPY="${FPY:-/usr/bin/python3}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"; back=0
(cd /tmp && LAB_DB="$LAB/lab.db" TZ=Asia/Kolkata "$FPY" -W ignore -B "$KDIR/apply_s1723.py" "$FIN" undo 2>&1 | tail -1)
for x in lab_master.py:589650eb lab_test_costs.py:9b1aaa8b; do f="${x%%:*}"; p="${x##*:}"; b="$FIN/$f.bak_S1723_$p"
  if [ "$(md5sum "$FIN/$f" | cut -c1-8)" = "$p" ]; then echo "$f is already $p"; back=$((back+1))
  elif [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = "$p" ]; then cat "$b" > "$FIN/$f" && echo "$f back to $p" && back=$((back+1))
  else echo "no S1723 backup of $f - left as it is ($(md5sum "$FIN/$f" | cut -c1-8))"; fi; done
[ "$back" = 2 ] || exit 1
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
(cd /tmp && LAB_DB="$LAB/lab.db" TZ=Asia/Kolkata "$FPY" -W ignore -B "$FIN/lab_volumes.py" refreeze "S1723 taken back" 2>&1 | tail -1 | cut -c1-200)
