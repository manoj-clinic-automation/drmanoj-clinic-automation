#!/bin/bash
# undo_s1722.sh -- S1722_LAB_COST_LIST taken back: lab_volumes.py 17f0e289 and lab_costs.py ad2177dd, lab_test_costs.py removed, finance restarted. The prices and
# costs typed meanwhile stay: they are lab_master's own, on Tests and packages. (Undo this one before undoing S1721.)
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"; back=0
for x in lab_volumes.py:17f0e289 lab_costs.py:ad2177dd; do f="${x%%:*}"; p="${x##*:}"; b="$FIN/$f.bak_S1722_$p"
  if [ "$(md5sum "$FIN/$f" | cut -c1-8)" = "$p" ]; then echo "$f is already $p"; back=$((back+1))
  elif [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = "$p" ]; then cat "$b" > "$FIN/$f" && echo "$f back to $p" && back=$((back+1))
  else echo "no S1722 backup of $f - left as it is ($(md5sum "$FIN/$f" | cut -c1-8))"; fi; done
[ "$back" = 2 ] || exit 1
rm -f "$FIN/lab_test_costs.py" && echo "lab_test_costs.py removed"
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
