#!/bin/bash
# undo_s1717.sh · kit S1717 · the three files back to their layered bytes (70ff84e2 / fda55ebe / eb6ca742), the scan app restarted. No data to undo.
set -u
R="${ROOT:-/root}"; n=0
for e in "assetapp/renewals_one.py:70ff84e2" "assetapp/sorting_desk.py:fda55ebe" "shared/scan_checks_s441.py:eb6ca742"; do
  f="$R/${e%%:*}"; b="$f.bak_S1717_${e##*:}"
  [ -f "$b" ] || { echo "!! no backup $b - that file left as it is"; continue; }
  \cp -p "$b" "$f"; find "$(dirname "$f")" -maxdepth 2 -name "$(basename "${f%.py}")*.pyc" -delete 2>/dev/null; n=$((n+1))
  echo "  $(basename "$f") $(md5sum "$f" | cut -c1-8) (expected ${e##*:})"
done
${SYSTEMCTL:-systemctl} restart "${ASVC:-assetapp}"
echo "S1717 UNDONE: $n of 3 files back; the scan app restarted"
