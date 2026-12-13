#!/bin/bash
# undo_s1257.sh -- puts amir_day.py (057723d3) and amir_visit.py (2133ac91) back from their backups, then restarts clinic-finance.
# The table s1257_told stays (unread); Amir\'s daily summary comes back.
set -u; ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; ok=1
for p in amir_day.py:057723d3 amir_visit.py:2133ac91; do f="${p%%:*}"; h="${p##*:}"; B="$ROOT/finance/$f.bak_S1257_$h"
  if [ -s "$B" ]; then \cp -p "$B" "$ROOT/finance/$f" && echo "$f put back at $(md5sum "$ROOT/finance/$f" | cut -c1-8)"; else echo "!! no backup $B"; ok=0; fi
done
[ "${NORESTART:-0}" = 1 ] || { "$SYSTEMCTL" restart clinic-finance && echo "clinic-finance restarted"; }
[ "$ok" = 1 ]
