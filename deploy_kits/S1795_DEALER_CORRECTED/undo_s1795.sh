#!/bin/bash
# undo_s1795.sh -- scan_gayab.py back from its backup, clinic-finance restarted.
set -u
FIN="${FIN:-/root/finance}"; L="scan_gayab.py:206891a1"
for x in $L; do f="${x%%:*}"; p="${x##*:}"; b="$FIN/$f.bak_S1795_$p"; [ -s "$b" ] || { echo "no backup of $f"; continue; }
  cat "$b" > "$FIN/.$f.u" && chmod --reference="$b" "$FIN/.$f.u" && mv -f "$FIN/.$f.u" "$FIN/$f"; echo "$f $(md5sum "$FIN/$f" | cut -c1-8) (was $p)"; done
"${SYSTEMCTL:-systemctl}" restart "${SVC:-clinic-finance}"; echo "S1795 UNDONE"
