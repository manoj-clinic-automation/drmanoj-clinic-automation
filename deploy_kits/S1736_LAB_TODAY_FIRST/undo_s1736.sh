#!/bin/bash
# undo_s1736.sh -- S1736_LAB_TODAY_FIRST taken back: the two files to their FROM pins, finance restarted. No data was changed.
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"; back=0
for x in lab_journey_web.py:3d36bd33 lab_bhawna_pages.py:5b5b3fbf; do f="${x%%:*}"; p="${x##*:}"; b="$FIN/$f.bak_S1736_$p"
  if [ "$(md5sum "$FIN/$f" | cut -c1-8)" = "$p" ]; then echo "$f is already $p"; back=$((back+1))
  elif [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = "$p" ]; then cat "$b" > "$FIN/$f" && echo "$f back to $p" && back=$((back+1))
  else echo "no S1736 backup of $f - left as it is ($(md5sum "$FIN/$f" | cut -c1-8))"; fi; done
[ "$back" = 2 ] || exit 1
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
