#!/bin/bash
# undo_s1756.sh -- the four files back from their backups, the new reader gone, clinic-finance restarted. The tables stay (nothing reads them).
set -u
ROOT="${ROOT:-/root}"; L="${LIST:-marg_ingest/signatures.json:19eb5f91 marg_ingest/marg_take.py:3aa1208b marg_ingest/marg_ingest.py:09cd260a finance/darpan_eod.py:a704431d}"
exec 8>>"${MLOCK:-/tmp/marg_ingest.lock}"; flock -w "${MWAIT:-120}" 8 || echo "(the collector's lock was not free; going on)"
for x in $L; do f="${x%%:*}"; p="${x##*:}"; b="$ROOT/$f.bak_S1756_$p"; [ -s "$b" ] || { echo "no backup of $f"; continue; }
  t="$(dirname "$ROOT/$f")/.$(basename "$f").u"; cat "$b" > "$t" && chmod --reference="$b" "$t" && mv -f "$t" "$ROOT/$f"; echo "$f $(md5sum "$ROOT/$f" | cut -c1-8) (was $p)"; done
rm -f "$ROOT/marg_ingest/marg_sale_book.py"; flock -u 8
"${SYSTEMCTL:-systemctl}" restart "${SVC:-clinic-finance}"; echo "S1756 UNDONE"
