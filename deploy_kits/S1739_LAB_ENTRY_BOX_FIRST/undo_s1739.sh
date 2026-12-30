#!/bin/bash
# undo_s1739.sh -- S1739_LAB_ENTRY_BOX_FIRST taken back: the file to its FROM pin (S1736's), finance restarted. No data was changed.
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"; back=0
for x in lab_journey_web.py:b3db00e6; do f="${x%%:*}"; p="${x##*:}"; b="$FIN/$f.bak_S1739_$p"
  if [ "$(md5sum "$FIN/$f" | cut -c1-8)" = "$p" ]; then echo "$f is already $p"; back=$((back+1))
  elif [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = "$p" ]; then cat "$b" > "$FIN/$f" && echo "$f back to $p" && back=$((back+1))
  else echo "no S1739 backup of $f - left as it is ($(md5sum "$FIN/$f" | cut -c1-8))"; fi; done
[ "$back" = 1 ] || exit 1
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
