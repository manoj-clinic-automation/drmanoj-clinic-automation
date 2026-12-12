#!/bin/bash
# undo_s1234.sh -- puts amir_visit.py back at 37c591e2 and amir_day.py back at f342387e from their backups, then restarts clinic-finance.
set -u; ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
for p in "amir_visit.py 37c591e2" "amir_day.py f342387e"; do set -- $p
  B="$ROOT/finance/$1.bak_S1234_$2"; [ -s "$B" ] || { echo "!! no backup $B"; continue; }
  \cp -p "$B" "$ROOT/finance/$1" && echo "$1 put back at $(md5sum "$ROOT/finance/$1" | cut -c1-8)"; done
[ "${NORESTART:-0}" = 1 ] || { "$SYSTEMCTL" restart clinic-finance && echo "clinic-finance restarted"; }
