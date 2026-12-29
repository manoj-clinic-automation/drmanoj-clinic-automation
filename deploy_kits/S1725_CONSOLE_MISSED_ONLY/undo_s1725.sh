#!/bin/bash
# undo_s1725.sh -- S1725_CONSOLE_MISSED_ONLY back out: calls_staff.py (4a015463) and call_list_page.py (a6440f08) from their backups, clinic-portal restarted. Nothing else was changed.
ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
for p in calls_staff.py:4a015463 call_list_page.py:a6440f08; do
  f=${p%%:*}; b="$ROOT/portal/$f.bak_S1725_${p##*:}"
  [ -s "$b" ] && \cp -p "$b" "$ROOT/portal/$f" && echo "$f restored ($(md5sum "$ROOT/portal/$f" | cut -c1-8))"
done
[ "${NORESTART:-0}" = 1 ] || { $SYSTEMCTL restart clinic-portal && echo "clinic-portal restarted"; }
