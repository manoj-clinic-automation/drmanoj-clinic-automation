#!/bin/bash
# undo_s1792.sh -- the three files back from their backups, clinic-finance restarted. The month's own rows stay.
set -u
FIN="${FIN:-/root/finance}"; L="scan_register.py:5617d3e8 amir_page.py:3c54057b amir_day.py:a0ba6c65"
for x in $L; do f="${x%%:*}"; p="${x##*:}"; b="$FIN/$f.bak_S1792_$p"; [ -s "$b" ] || { echo "no backup of $f"; continue; }
  cat "$b" > "$FIN/.$f.u" && chmod --reference="$b" "$FIN/.$f.u" && mv -f "$FIN/.$f.u" "$FIN/$f"; echo "$f $(md5sum "$FIN/$f" | cut -c1-8) (was $p)"; done
"${SYSTEMCTL:-systemctl}" restart "${SVC:-clinic-finance}"; echo "S1792 UNDONE"
