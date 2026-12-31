#!/bin/bash
# undo_s1761.sh -- the two files back from their backups, anydesk_book.py gone, clinic-finance restarted. The tables stay; nothing reads them. The medical
# PC goes on keeping AnyDesk's lines beside itself and sends none (the door no longer says it takes them).
set -u
FIN="${FIN:-/root/finance}"; L="${LIST:-marg_door.py:1296f1be amir_page.py:d84e5b24}"
for x in $L; do f="${x%%:*}"; p="${x##*:}"; b="$FIN/$f.bak_S1761_$p"; [ -s "$b" ] || { echo "no backup of $f"; continue; }
  cat "$b" > "$FIN/.$f.u" && chmod --reference="$b" "$FIN/.$f.u" && mv -f "$FIN/.$f.u" "$FIN/$f"; echo "$f $(md5sum "$FIN/$f" | cut -c1-8) (was $p)"; done
rm -f "$FIN/anydesk_book.py"; "${SYSTEMCTL:-systemctl}" restart "${SVC:-clinic-finance}"; echo "S1761 UNDONE"
