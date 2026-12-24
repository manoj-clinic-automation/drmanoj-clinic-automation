#!/bin/bash
# undo_s1588.sh -- S1588_OT_STORE_NAMES: every OT store row it touched put back exactly (names and links) from its backup.
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"; ROOT="${ROOT:-/root}"; APY="${APY:-/usr/bin/python3}"
DB="${ASSETS_DB_LIVE:-$ROOT/assetapp/assets.db}"; BK="$ROOT/assetapp/s1588_names_backup.json"
[ -f "$BK" ] || { echo "!! no backup $BK - nothing changed"; exit 1; }
"$APY" -B "$KDIR/s1588_names.py" undo "$DB" "$BK" && mv -f "$BK" "$BK.undone_$(date +%Y%m%d_%H%M%S)" && echo "S1588 UNDONE"
