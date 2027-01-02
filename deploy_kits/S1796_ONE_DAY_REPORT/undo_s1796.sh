#!/bin/bash
# undo_s1796.sh -- the spine's four files back from their backups, clinic-finance restarted.
set -u
SP="${FIN:-/root/finance}/spine"
for x in marg_read.py:55efcbf7 spine_build.py:e6997c97 spine_evidence.py:0fcf6c64 selftest_spine.py:a05229e1; do f="${x%%:*}"; p="${x##*:}"; b="$SP/$f.bak_S1796_$p"; [ -s "$b" ] || { echo "no backup of $f"; continue; }
  cat "$b" > "$SP/.$f.u" && chmod --reference="$b" "$SP/.$f.u" && mv -f "$SP/.$f.u" "$SP/$f"; echo "$f $(md5sum "$SP/$f" | cut -c1-8) (was $p)"; done
"${SYSTEMCTL:-systemctl}" restart "${SVC:-clinic-finance}"; echo "S1796 UNDONE"
