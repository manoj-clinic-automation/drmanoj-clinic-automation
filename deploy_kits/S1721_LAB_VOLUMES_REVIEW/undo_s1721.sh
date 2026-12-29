#!/bin/bash
# undo_s1721.sh -- S1721_LAB_VOLUMES_REVIEW taken back: lab_volumes.py 89d36100 and lab_test_list.py ab3bbb0a, finance restarted, the closed months frozen
# again by those files. The column n_cost stays, unused. lab.db's own backup (lab.db.bak_S1721_*) is not touched.
FIN="${FIN:-/root/finance}"; FPY="${FPY:-/usr/bin/python3}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"; back=0
for x in lab_volumes.py:89d36100 lab_test_list.py:ab3bbb0a; do f="${x%%:*}"; p="${x##*:}"; b="$FIN/$f.bak_S1721_$p"
  if [ "$(md5sum "$FIN/$f" | cut -c1-8)" = "$p" ]; then echo "$f is already $p"; back=$((back+1))
  elif [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = "$p" ]; then cat "$b" > "$FIN/$f" && echo "$f back to $p" && back=$((back+1))
  else echo "no S1721 backup of $f - left as it is ($(md5sum "$FIN/$f" | cut -c1-8))"; fi; done
[ "$back" = 2 ] || exit 1
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
(cd /tmp && TZ=Asia/Kolkata "$FPY" -W ignore -B "$FIN/lab_volumes.py" refreeze "S1721 taken back" 2>&1 | tail -1 | cut -c1-200)
