#!/bin/bash
# undo_s1689.sh · kit S1689 · the data step undone (the 13 lines and their moves back as they were, the two sheets removed), then
# ot_store.py back to 05bb4802 and ot_count.py back to dfe1c309, the scan app restarted.
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"
AD="${ROOT:-/root}/assetapp"; DB="${ASSETS_DB_FILE:-$AD/assets.db}"; APY="${APY:-/usr/bin/python3}"
BS="$AD/ot_store.py.bak_S1689_05bb4802"; BC="$AD/ot_count.py.bak_S1689_dfe1c309"
[ -f "$BS" ] && [ -f "$BC" ] || { echo "!! no backups $BS / $BC - nothing done"; exit 1; }
if [ -f "$AD/.s1689_data_undo.json" ]; then
  (cd /tmp && "$APY" -B "$KDIR/data_s1689.py" --db "$DB" --undo-file "$AD/.s1689_data_undo.json" --undo) || { echo "!! the data undo failed - files left as they are"; exit 1; }
else echo "   (no data undo file - the data step was not run or is already undone)"; fi
\cp -p "$BS" "$AD/ot_store.py"; \cp -p "$BC" "$AD/ot_count.py"
find "$AD" -maxdepth 2 \( -name "ot_store*.pyc" -o -name "ot_count*.pyc" \) -delete 2>/dev/null
${SYSTEMCTL:-systemctl} restart "${ASVC:-assetapp}"
echo "S1689 UNDONE: ot_store.py $(md5sum "$AD/ot_store.py" | cut -c1-8) (expected 05bb4802), ot_count.py $(md5sum "$AD/ot_count.py" | cut -c1-8) (expected dfe1c309); the scan app restarted"
