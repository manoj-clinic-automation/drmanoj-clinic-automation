#!/bin/bash
# undo_s1783.sh -- the two files back from their backups, the new one taken out, clinic-finance restarted.
set -u
FIN="${FIN:-/root/finance}"; L="amir_page.py:bcc1bf01 scan_register.py:5d16c082"
for x in $L; do f="${x%%:*}"; p="${x##*:}"; b="$FIN/$f.bak_S1783_$p"; [ -s "$b" ] || { echo "no backup of $f"; continue; }
  cat "$b" > "$FIN/.$f.u" && chmod --reference="$b" "$FIN/.$f.u" && mv -f "$FIN/.$f.u" "$FIN/$f"; echo "$f $(md5sum "$FIN/$f" | cut -c1-8) (was $p)"; done
rm -f "$FIN/amir_how.py" && echo "amir_how.py taken out"
"${SYSTEMCTL:-systemctl}" restart "${SVC:-clinic-finance}"; echo "S1783 UNDONE"
