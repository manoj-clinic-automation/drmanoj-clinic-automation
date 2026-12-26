#!/bin/bash
# undo_s1648.sh · kit S1648 · the data step put back (from stk_s1648_undo), stk_books.py back to 8c29e785, stk_sets.py set aside,
#   the scan app restarted.
set -u
AD="${ROOT:-/root}/assetapp"; DBL="${ASSETS_DB_LIVE:-$AD/assets.db}"; BF="$AD/stk_books.py"; SSF="$AD/stk_sets.py"; BAK="$BF.bak_S1648_8c29e785"
APY="${APY:-/usr/bin/python3}"
[ -f "$BAK" ] || { echo "!! no backup $BAK - nothing done"; exit 1; }
if [ -f "$SSF" ]; then echo "the data step: $(cd "$AD" && "$APY" -W ignore -B "$SSF" --undo "$DBL" 2>&1 | tail -1)"; fi
\cp -p "$BAK" "$BF"; [ -f "$SSF" ] && mv -f "$SSF" "$SSF.off_S1648_$(date +%Y%m%d_%H%M%S)"
find "$AD" -maxdepth 2 -name "stk_*.pyc" -delete 2>/dev/null
${SYSTEMCTL:-systemctl} restart "${ASVC:-assetapp}"
echo "S1648 UNDONE: stk_books.py $(md5sum "$BF" | cut -c1-8) (8c29e785 expected); stk_sets.py set aside; the scan app restarted"
