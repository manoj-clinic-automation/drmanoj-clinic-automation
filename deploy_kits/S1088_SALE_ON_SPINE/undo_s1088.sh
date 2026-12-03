#!/bin/bash
# undo_s1088.sh -- kit S1088_SALE_ON_SPINE: sale_attribution.py back to 82b4f526 (S274); its two derived tables made again by the old file.
# Refused when the file is no longer the kit's own bytes (a later kit changed it -- that kit's undo first).
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"; ROOT="${ROOT:-/root}"; APY="${APY:-/usr/bin/python3}"; LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"
F="$ROOT/finance/sale_attribution.py"; TO="$(awk '{print $1}' "$KDIR/TO_PINS.md5")"; FROM="$(awk '{print $1}' "$KDIR/FROM_PINS.md5")"
B="$F.bak_S1088_${FROM:0:8}"
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
[ "$(m5 "$F")" = "$FROM" ] && { echo "S1088: nothing to undo - the old file is there."; exit 0; }
[ "$(m5 "$F")" = "$TO" ] || { echo "!! sale_attribution.py is $(m5 "$F" | cut -c1-8) - a later change; undo that first. Nothing done."; exit 1; }
[ "$(m5 "$B")" = "$FROM" ] || { echo "!! the backup $B is missing or not ${FROM:0:8}. Nothing done. Tell Claude."; exit 1; }
\cp -p "$B" "$F" && [ "$(m5 "$F")" = "$FROM" ] || { echo "!! could not put the old file back. Tell Claude."; exit 1; }
(cd "$ROOT/finance" && "$APY" -W ignore -B -c "import sqlite3,sys; c=sqlite3.connect(sys.argv[1], timeout=60); c.execute('PRAGMA busy_timeout=60000'); c.execute('DROP TABLE IF EXISTS sale_line_discount'); c.execute('DROP TABLE IF EXISTS sale_bill_attrib'); c.commit()" "$LIVE_DB")
R=$(cd "$ROOT/finance" && TZ=Asia/Kolkata "$APY" -W ignore -B sale_attribution.py --db "$LIVE_DB" --build 2>&1 | grep "lines with a ruling" | head -1)
echo "S1088 UNDONE $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'): sale_attribution.py back to ${FROM:0:8}; tables rebuilt by it: ${R:-at the next run}"
