#!/bin/bash
# undo_s1727.sh -- S1727_LAB_NOTES_MARKS_SLIPS taken back: the wordings nobody has OK'd since go back to the ones before, the four files to their FROM pins, lab_notes.py
# removed, finance restarted. Slips already joined stay joined (they are right). lab.db.bak_S1727_* stays.
FIN="${FIN:-/root/finance}"; LAB="${LAB:-/root/labdata}"; FPY="${FPY:-/usr/bin/python3}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"; back=0
KDIR="$(cd "$(dirname "$0")" && pwd)"
[ -f "$FIN/lab_notes.py" ] && (cd /tmp && TZ=Asia/Kolkata "$FPY" -W ignore -B "$KDIR/apply_s1727.py" "$FIN" "$LAB/lab.db" "$KDIR/notes_s1727.json" --undo --write)
for x in lab_door.py:10eebf96 lab_report_check.py:64eaf6a6 lab_collect.py:6db1d5b8 lab_typed.py:df1fd61f; do f="${x%%:*}"; p="${x##*:}"; b="$FIN/$f.bak_S1727_$p"
  if [ "$(md5sum "$FIN/$f" | cut -c1-8)" = "$p" ]; then echo "$f is already $p"; back=$((back+1))
  elif [ -f "$b" ] && [ "$(md5sum "$b" | cut -c1-8)" = "$p" ]; then cat "$b" > "$FIN/$f" && echo "$f back to $p" && back=$((back+1))
  else echo "no S1727 backup of $f - left as it is ($(md5sum "$FIN/$f" | cut -c1-8))"; fi; done
[ "$back" = 4 ] || exit 1
rm -f "$FIN/lab_notes.py" && echo "lab_notes.py removed"
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
