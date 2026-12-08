#!/bin/bash
# undo_s1190.sh -- kit S1190 part 1: takes the crontab line out, moves lab_reader.py / lab_health.py and the
# database aside (renamed with .undone_<time>, never deleted -- lab.db holds patient data: it stays in /root/labdata,
# mode 700). Nothing else was changed by the kit.
LAB="${LAB:-/root/labdata}"; CRONTAB="${CRONTAB:-crontab}"; TAG="# S1190_LAB_READER"; T=$(date +%Y%m%d_%H%M%S)
if "$CRONTAB" -l 2>/dev/null | grep -q -F -- "$TAG"; then
  "$CRONTAB" -l > /tmp/s1190u.raw && grep -v -F -- "$TAG" /tmp/s1190u.raw > /tmp/s1190u.back
  if [ -s /tmp/s1190u.back ]; then "$CRONTAB" - < /tmp/s1190u.back && echo "crontab line out"; else echo "!! the crontab would be left empty - NOT written"; fi
  rm -f /tmp/s1190u.raw /tmp/s1190u.back
else echo "no crontab line"; fi
for f in lab_reader.py lab_health.py lab.db lab.db-wal lab.db-shm reader_health.json; do
  [ -e "$LAB/$f" ] && mv -f "$LAB/$f" "$LAB/$f.undone_$T" && echo "moved aside: $f"; done
echo "undo done (keep/ and the snapshots in incoming/ are left as they are)"
