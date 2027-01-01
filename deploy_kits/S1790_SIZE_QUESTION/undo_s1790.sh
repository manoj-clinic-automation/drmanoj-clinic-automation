#!/bin/bash
# undo_s1790.sh -- the two files back from their backups, clinic-finance restarted.
set -u
FIN="${FIN:-/root/finance}"; L="strength_check.py:f7caf516 order_d1053_msg.py:80095cf7"
for x in $L; do f="${x%%:*}"; p="${x##*:}"; b="$FIN/$f.bak_S1790_$p"; [ -s "$b" ] || { echo "no backup of $f"; continue; }
  cat "$b" > "$FIN/.$f.u" && chmod --reference="$b" "$FIN/.$f.u" && mv -f "$FIN/.$f.u" "$FIN/$f"; echo "$f $(md5sum "$FIN/$f" | cut -c1-8) (was $p)"; done
"${SYSTEMCTL:-systemctl}" restart "${SVC:-clinic-finance}"; echo "S1790 UNDONE"
