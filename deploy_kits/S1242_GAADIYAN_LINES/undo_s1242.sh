#!/bin/bash
# undo_s1242.sh -- puts month_jobs.py (c8200bff), aaj_duties.json (5c3247bc) and aaj_seed.py (91c9d3ef) back from their S1242 backups,
# then restarts clinic-finance. Refused for a file a later change has moved.
set -u; ROOT="${ROOT:-/root}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; KDIR="$(cd "$(dirname "$0")" && pwd)"
FILES=("finance/month_jobs.py c8200bff" "finance/aaj_duties.json 5c3247bc" "finance/aaj_seed.py 91c9d3ef")
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
for e in "${FILES[@]}"; do set -- $e; B="$ROOT/$1.bak_S1242_$2"
  [ -s "$B" ] || { echo "!! no backup $B - nothing undone"; exit 1; }
  cur=$(m5 "$ROOT/$1"); to=$(awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5")
  [ "$cur" = "$to" ] || [ "${cur:0:8}" = "$2" ] || { echo "!! $ROOT/$1 is ${cur:0:8} - a later change. STOP, nothing undone. Tell Claude."; exit 1; }; done
for e in "${FILES[@]}"; do set -- $e; \cp -p "$ROOT/$1.bak_S1242_$2" "$ROOT/$1" && echo "$(basename "$1") put back at $(m5 "$ROOT/$1" | cut -c1-8)"; done
[ "${NORESTART:-0}" = 1 ] || { "$SYSTEMCTL" restart clinic-finance && echo "clinic-finance restarted"; }
