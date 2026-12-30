#!/bin/bash
# undo_s1754.sh -- the seven files back from their backups, order_one.py gone, clinic-finance restarted. Its tables stay; nothing reads them. A day marked
# "no order today" stays closed as "Close today's system list" left it (the owner opens it on his page).
set -u
FIN="${FIN:-/root/finance}"; L="${LIST:-order_road.py:1f0d4b96 order_today.py:5a989fde order_d1053.py:c90e85d9 order_day_watch.py:ac5fedba order_owner.py:d04f2e43 darpan_kal.py:82c674c4 darpan_kal.html:45c35a59}"
for x in $L; do f="${x%%:*}"; p="${x##*:}"; b="$FIN/$f.bak_S1754_$p"; [ -s "$b" ] || { echo "no backup of $f"; continue; }
  cat "$b" > "$FIN/.$f.u" && chmod --reference="$b" "$FIN/.$f.u" && mv -f "$FIN/.$f.u" "$FIN/$f"; echo "$f $(md5sum "$FIN/$f" | cut -c1-8) (was $p)"; done
rm -f "$FIN/order_one.py"; "${SYSTEMCTL:-systemctl}" restart "${SVC:-clinic-finance}"; echo "S1754 UNDONE"
