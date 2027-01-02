#!/bin/bash
# undo_s1808.sh -- darpan_kal.py and order_flow.py back from their backups, clinic-finance restarted.
set -u
FIN="${FIN:-/root/finance}"; L="darpan_kal.py:ad371e50 order_flow.py:943f0289"
for x in $L; do f="${x%%:*}"; p="${x##*:}"; b="$FIN/$f.bak_S1808_$p"; [ -s "$b" ] || { echo "no backup of $f"; continue; }
  cat "$b" > "$FIN/.$f.u" && chmod --reference="$b" "$FIN/.$f.u" && mv -f "$FIN/.$f.u" "$FIN/$f"; echo "$f $(md5sum "$FIN/$f" | cut -c1-8) (was $p)"; done
"${SYSTEMCTL:-systemctl}" restart "${SVC:-clinic-finance}"; echo "S1808 UNDONE"
