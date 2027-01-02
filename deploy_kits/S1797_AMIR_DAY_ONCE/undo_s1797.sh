#!/bin/bash
# undo_s1797.sh -- the three files back from their backups, clinic-finance restarted.
set -u
FIN="${FIN:-/root/finance}"; L="amir_day.py:b79fdd47 amir_page.py:85891d2a amir_visit.py:baaf95ad"
for x in $L; do f="${x%%:*}"; p="${x##*:}"; b="$FIN/$f.bak_S1797_$p"; [ -s "$b" ] || { echo "no backup of $f"; continue; }
  cat "$b" > "$FIN/.$f.u" && chmod --reference="$b" "$FIN/.$f.u" && mv -f "$FIN/.$f.u" "$FIN/$f"; echo "$f $(md5sum "$FIN/$f" | cut -c1-8) (was $p)"; done
"${SYSTEMCTL:-systemctl}" restart "${SVC:-clinic-finance}"; echo "S1797 UNDONE"
