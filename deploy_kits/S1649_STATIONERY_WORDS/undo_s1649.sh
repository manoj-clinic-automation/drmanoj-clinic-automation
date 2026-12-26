#!/bin/bash
# undo_s1649.sh · kit S1649 · stationery.py back to daae6711, stk_counts.py back to c76bb571, the scan app restarted.
set -u
AD="${ROOT:-/root}/assetapp"; SF="$AD/stationery.py"; CF="$AD/stk_counts.py"; BS="$SF.bak_S1649_daae6711"; BC="$CF.bak_S1649_c76bb571"
[ -f "$BS" ] && [ -f "$BC" ] || { echo "!! no backup $BS / $BC - nothing done"; exit 1; }
\cp -p "$BS" "$SF"; \cp -p "$BC" "$CF"
find "$AD" -maxdepth 2 -name "stationery*.pyc" -delete 2>/dev/null; find "$AD" -maxdepth 2 -name "stk_counts*.pyc" -delete 2>/dev/null
${SYSTEMCTL:-systemctl} restart "${ASVC:-assetapp}"
echo "S1649 UNDONE: stationery.py $(md5sum "$SF" | cut -c1-8) . stk_counts.py $(md5sum "$CF" | cut -c1-8) (daae6711 . c76bb571 expected); the scan app restarted"
