#!/bin/bash
# undo_s1758.sh -- the three files back from their backups, the two new ones gone, clinic-finance restarted. The tables stay; nothing reads them. The old
# wrong-batch vouchers stay closed; the next Batch Stock makes the ones still needed again.
set -u
FIN="${FIN:-/root/finance}"; L="${LIST:-amir_day.py:f1365c0b amir_visit.py:1f4c0fa9 expiry_watch.py:aee32de1}"
for x in $L; do f="${x%%:*}"; p="${x##*:}"; b="$FIN/$f.bak_S1758_$p"; [ -s "$b" ] || { echo "no backup of $f"; continue; }
  cat "$b" > "$FIN/.$f.u" && chmod --reference="$b" "$FIN/.$f.u" && mv -f "$FIN/.$f.u" "$FIN/$f"; echo "$f $(md5sum "$FIN/$f" | cut -c1-8) (was $p)"; done
rm -f "$FIN/amir_page.py" "$FIN/amir_vouchers.py"; "${SYSTEMCTL:-systemctl}" restart "${SVC:-clinic-finance}"; echo "S1758 UNDONE"
