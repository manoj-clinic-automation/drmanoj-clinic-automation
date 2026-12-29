#!/bin/bash
# undo_s1724.sh -- S1724_LAB_BOTTLE_TESTS taken back: lab_test_costs.py 64407901 and lab_door.py 963d2788, lab_bottles.py removed, finance restarted. What the staff
# typed stays in lab.db (kind m_bottle), read by nothing; costs he accepted stay. (Undo this one before undoing S1723.)
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"; back=0
for x in lab_door.py:963d2788 lab_test_costs.py:64407901; do f="${x%%:*}"; p="${x##*:}"; b="$FIN/$f.bak_S1724_$p"
  if [ "$(md5sum "$FIN/$f" | cut -c1-8)" = "$p" ]; then echo "$f is already $p"; back=$((back+1))
  elif [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = "$p" ]; then cat "$b" > "$FIN/$f" && echo "$f back to $p" && back=$((back+1))
  else echo "no S1724 backup of $f - left as it is ($(md5sum "$FIN/$f" | cut -c1-8))"; fi; done
[ "$back" = 2 ] || exit 1
rm -f "$FIN/lab_bottles.py" && echo "lab_bottles.py removed"
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
