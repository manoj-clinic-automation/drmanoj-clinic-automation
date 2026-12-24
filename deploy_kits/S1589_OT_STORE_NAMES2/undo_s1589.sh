#!/bin/bash
# undo_s1589.sh -- S1589_OT_STORE_NAMES2: every OT store row it touched put back exactly, its kit lines re-pointed back, the two lines it added switched off.
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"; ROOT="${ROOT:-/root}"; APY="${APY:-/usr/bin/python3}"
DB="${ASSETS_DB_LIVE:-$ROOT/assetapp/assets.db}"; BK="$ROOT/assetapp/s1589_names_backup.json"
[ -f "$BK" ] || { echo "!! no backup $BK - nothing changed"; exit 1; }
"$APY" -B "$KDIR/s1589_names.py" undo "$DB" "$BK" && mv -f "$BK" "$BK.undone_$(date +%Y%m%d_%H%M%S)" && echo "S1589 UNDONE"
