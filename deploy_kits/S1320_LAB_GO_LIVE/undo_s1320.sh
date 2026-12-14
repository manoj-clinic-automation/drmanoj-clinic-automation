#!/bin/bash
# undo_s1320.sh -- takes S1320_LAB_GO_LIVE back: both switches off (golive_s1304.sh off, golive_s1281.sh off -- every old
# lab page exactly as before, entries kept) and tile_grants.json v57 from its backup. No restart needed.
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"
FIN="${FIN:-/root/finance}"; FDB="${FDB:-$FIN/finance.db}"; PD="${PD:-/root/portal}"
FIN="$FIN" FDB="$FDB" bash "$KDIR/golive_s1304.sh" off | tail -1
FIN="$FIN" FDB="$FDB" bash "$KDIR/golive_s1281.sh" off | tail -1
B="$PD/tile_grants.json.bak_S1320_c873df9a"
if [ -f "$B" ]; then cp -p "$B" "$PD/tile_grants.json" && echo "tile_grants.json put back ($(md5sum "$PD/tile_grants.json" | cut -c1-8))"
else echo "!! no backup $B -- tile_grants.json left as it is"; fi
