#!/bin/bash
# undo_s1785.sh -- amir_page.py back from its backup, the new one taken out, clinic-finance restarted.
set -u
FIN="${FIN:-/root/finance}"; L="amir_page.py:99bca836"
for x in $L; do f="${x%%:*}"; p="${x##*:}"; b="$FIN/$f.bak_S1785_$p"; [ -s "$b" ] || { echo "no backup of $f"; continue; }
  cat "$b" > "$FIN/.$f.u" && chmod --reference="$b" "$FIN/.$f.u" && mv -f "$FIN/.$f.u" "$FIN/$f"; echo "$f $(md5sum "$FIN/$f" | cut -c1-8) (was $p)"; done
rm -f "$FIN/amir_punch.py" && echo "amir_punch.py taken out"
"${SYSTEMCTL:-systemctl}" restart "${SVC:-clinic-finance}"; echo "S1785 UNDONE"
