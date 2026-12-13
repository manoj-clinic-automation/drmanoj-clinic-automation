#!/bin/bash
# undo_s1256.sh -- puts amir_day.py (cf22678e) and amir_visit.py (2628b7a6) back from their backups, then restarts clinic-finance.
# The table s1256_register stays (unread); step-1 answers 'remote' stay in the log.
set -u; ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; ok=1
for p in amir_day.py:cf22678e amir_visit.py:2628b7a6; do f="${p%%:*}"; h="${p##*:}"; B="$ROOT/finance/$f.bak_S1256_$h"
  if [ -s "$B" ]; then \cp -p "$B" "$ROOT/finance/$f" && echo "$f put back at $(md5sum "$ROOT/finance/$f" | cut -c1-8)"; else echo "!! no backup $B"; ok=0; fi
done
[ "${NORESTART:-0}" = 1 ] || { "$SYSTEMCTL" restart clinic-finance && echo "clinic-finance restarted"; }
[ "$ok" = 1 ]
