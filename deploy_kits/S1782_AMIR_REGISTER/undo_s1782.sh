#!/bin/bash
# undo_s1782.sh -- the two files back from their backups, clinic-finance restarted.
set -u
FIN="${FIN:-/root/finance}"; L="amir_page.py:bcc1bf01 scan_register.py:5d16c082"
for x in $L; do f="${x%%:*}"; p="${x##*:}"; b="$FIN/$f.bak_S1782_$p"; [ -s "$b" ] || { echo "no backup of $f"; continue; }
  cat "$b" > "$FIN/.$f.u" && chmod --reference="$b" "$FIN/.$f.u" && mv -f "$FIN/.$f.u" "$FIN/$f"; echo "$f $(md5sum "$FIN/$f" | cut -c1-8) (was $p)"; done
"${SYSTEMCTL:-systemctl}" restart "${SVC:-clinic-finance}"; echo "S1782 UNDONE"
