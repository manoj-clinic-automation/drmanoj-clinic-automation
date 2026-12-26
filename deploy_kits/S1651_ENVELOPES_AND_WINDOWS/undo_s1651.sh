#!/bin/bash
# undo_s1651.sh · kit S1651 · the five files back to their S1649/S1648/S1646 bytes, stk_env.py moved aside, the scan app restarted.
set -u
AD="${ROOT:-/root}/assetapp"
FROM="stationery.py:4b37e1c0 stk_sets.py:2cdd8ffc stk_give.py:777b0e90 stk_history.py:2405bf7d stk_numbers.py:d4ac9c1c"
for p in $FROM; do [ -f "$AD/${p%%:*}.bak_S1651_${p##*:}" ] || { echo "!! no backup $AD/${p%%:*}.bak_S1651_${p##*:} - nothing done"; exit 1; }; done
for p in $FROM; do \cp -p "$AD/${p%%:*}.bak_S1651_${p##*:}" "$AD/${p%%:*}"; done
[ -f "$AD/stk_env.py" ] && mv -f "$AD/stk_env.py" "$AD/stk_env.py.undone_S1651_$(date +%Y%m%d_%H%M%S)"
find "$AD" -maxdepth 2 \( -name "stationery*.pyc" -o -name "stk_*.pyc" \) -delete 2>/dev/null
${SYSTEMCTL:-systemctl} restart "${ASVC:-assetapp}"
echo "S1651 UNDONE: $(for p in $FROM; do printf '%s %s . ' "${p%%:*}" "$(md5sum "$AD/${p%%:*}" | cut -c1-8)"; done)stk_env.py moved aside (expected the pins named); the scan app restarted"
