#!/bin/bash
# undo_s1646.sh · kit S1646 · the data step put back (from stk_s1646_undo), stk_numbers / stk_give / stk_history / stk_counts back to
#   197bdc0a / e600fe5b / 946268e2 / 55180949, stk_books.py set aside, the scan app restarted.
set -u
AD="${ROOT:-/root}/assetapp"; DBL="${ASSETS_DB_LIVE:-$AD/assets.db}"; BF="$AD/stk_books.py"
APY="${APY:-/usr/bin/python3}"
for p in stk_numbers.py:197bdc0a stk_give.py:e600fe5b stk_history.py:946268e2 stk_counts.py:55180949; do
  [ -f "$AD/${p%%:*}.bak_S1646_${p##*:}" ] || { echo "!! no backup $AD/${p%%:*}.bak_S1646_${p##*:} - nothing done"; exit 1; }; done
if [ -f "$BF" ]; then echo "the data step: $(cd "$AD" && "$APY" -W ignore -B "$BF" --undo "$DBL" 2>&1 | tail -1)"; fi
for p in stk_numbers.py:197bdc0a stk_give.py:e600fe5b stk_history.py:946268e2 stk_counts.py:55180949; do \cp -p "$AD/${p%%:*}.bak_S1646_${p##*:}" "$AD/${p%%:*}"; done
[ -f "$BF" ] && mv -f "$BF" "$BF.off_S1646_$(date +%Y%m%d_%H%M%S)"
find "$AD" -maxdepth 2 -name "stk_*.pyc" -delete 2>/dev/null
${SYSTEMCTL:-systemctl} restart "${ASVC:-assetapp}"
echo "S1646 UNDONE: stk_numbers $(md5sum "$AD/stk_numbers.py" | cut -c1-8) . stk_give $(md5sum "$AD/stk_give.py" | cut -c1-8) . stk_history $(md5sum "$AD/stk_history.py" | cut -c1-8) . stk_counts $(md5sum "$AD/stk_counts.py" | cut -c1-8) (197bdc0a . e600fe5b . 946268e2 . 55180949 expected); stk_books.py set aside; the scan app restarted"
