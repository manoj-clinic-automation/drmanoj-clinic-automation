#!/bin/bash
# undo_s1642.sh · kit S1642 · the data step put back (old values from stk_s1642_undo; the triggers and the set guard dropped),
#   stationery.py back to 7cc31178, stk_counts.py set aside, the scan app restarted.
set -u
AD="${ROOT:-/root}/assetapp"; DBL="${ASSETS_DB_LIVE:-$AD/assets.db}"; SF="$AD/stationery.py"; CF="$AD/stk_counts.py"; BS="$SF.bak_S1642_7cc31178"
APY="${APY:-/usr/bin/python3}"
[ -f "$BS" ] || { echo "!! no backup $BS - nothing done"; exit 1; }
if [ -f "$CF" ]; then echo "the data step: $(cd "$AD" && "$APY" -W ignore -B "$CF" --undo "$DBL" 2>&1 | tail -1)"; fi
\cp -p "$BS" "$SF"; [ -f "$CF" ] && mv -f "$CF" "$CF.off_S1642_$(date +%Y%m%d_%H%M%S)"
find "$AD" -maxdepth 2 -name "stk_counts*.pyc" -delete 2>/dev/null
${SYSTEMCTL:-systemctl} restart "${ASVC:-assetapp}"
echo "S1642 UNDONE: stationery.py $(md5sum "$SF" | cut -c1-8) (7cc31178 expected); stk_counts.py set aside; the scan app restarted"
