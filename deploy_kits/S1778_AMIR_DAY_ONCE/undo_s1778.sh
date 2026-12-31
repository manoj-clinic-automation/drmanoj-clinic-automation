#!/bin/bash
# undo_s1778.sh -- the three files back from their backups, clinic-finance restarted.
set -u
FIN="${FIN:-/root/finance}"; L="amir_day.py:a0ba6c65 amir_page.py:bcc1bf01 amir_visit.py:baaf95ad"
for x in $L; do f="${x%%:*}"; p="${x##*:}"; b="$FIN/$f.bak_S1778_$p"; [ -s "$b" ] || { echo "no backup of $f"; continue; }
  cat "$b" > "$FIN/.$f.u" && chmod --reference="$b" "$FIN/.$f.u" && mv -f "$FIN/.$f.u" "$FIN/$f"; echo "$f $(md5sum "$FIN/$f" | cut -c1-8) (was $p)"; done
"${SYSTEMCTL:-systemctl}" restart "${SVC:-clinic-finance}"; echo "S1778 UNDONE"
