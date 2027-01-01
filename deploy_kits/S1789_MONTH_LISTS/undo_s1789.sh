#!/bin/bash
# undo_s1789.sh -- the three files back from their backups, staff_jobs.py taken out, clinic-finance restarted. The month's own rows stay.
set -u
FIN="${FIN:-/root/finance}"; L="purchase_statement.py:d83e6cbd check_screens.py:9a27450d darpan_home.py:4eec3600"
for x in $L; do f="${x%%:*}"; p="${x##*:}"; b="$FIN/$f.bak_S1789_$p"; [ -s "$b" ] || { echo "no backup of $f"; continue; }
  cat "$b" > "$FIN/.$f.u" && chmod --reference="$b" "$FIN/.$f.u" && mv -f "$FIN/.$f.u" "$FIN/$f"; echo "$f $(md5sum "$FIN/$f" | cut -c1-8) (was $p)"; done
rm -f "$FIN/staff_jobs.py" && echo "staff_jobs.py taken out"
"${SYSTEMCTL:-systemctl}" restart "${SVC:-clinic-finance}"; echo "S1789 UNDONE"
