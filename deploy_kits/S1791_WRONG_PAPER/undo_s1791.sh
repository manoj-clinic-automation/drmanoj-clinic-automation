#!/bin/bash
# undo_s1791.sh -- the four files back from their backups, clinic-finance restarted.
set -u
FIN="${FIN:-/root/finance}"; L="scan_register.py:fd38fef2 scan_ask.py:bea31182 staff_jobs.py:d3dddd16 purchase_statement.py:e7f50a8b"
for x in $L; do f="${x%%:*}"; p="${x##*:}"; b="$FIN/$f.bak_S1791_$p"; [ -s "$b" ] || { echo "no backup of $f"; continue; }
  cat "$b" > "$FIN/.$f.u" && chmod --reference="$b" "$FIN/.$f.u" && mv -f "$FIN/.$f.u" "$FIN/$f"; echo "$f $(md5sum "$FIN/$f" | cut -c1-8) (was $p)"; done
rm -f "$FIN/wrong_paper.py" && echo "wrong_paper.py taken out"
"${SYSTEMCTL:-systemctl}" restart "${SVC:-clinic-finance}"; echo "S1791 UNDONE"
