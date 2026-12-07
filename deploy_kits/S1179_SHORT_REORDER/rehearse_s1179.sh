#!/bin/bash
# rehearse_s1179.sh ROOTDIR [STEP] (ROOTDIR/root holds a live-shaped finance/ with finance.db) -- the installer on a made-up root (service,
# doors and log faked): dry . install . again . undo . red at 4 . red at 5 . red after the word . files at FROM, book.pages and short.since back.
set -u; F="$1"; ONLY="${2:-}"; K="$(cd "$(dirname "$0")" && pwd)"; n=0; t=0
mkdir -p "$F/bin" "$F/root/deploy" "$F/tmp"; printf '#!/bin/bash\necho 200\n' > "$F/bin/ok200"; chmod +x "$F/bin/ok200"
E="ROOT=$F/root LOCK=$F/root/deploy/.lock TMPW=$F/tmp APY=python3 VPY=python3 SYSTEMCTL=true HEALTH_CMD=$F/bin/ok200 DOOR_CMD=$F/bin/ok200 LOG_CMD=true NAP=0 LIVE_DB=$F/root/finance/finance.db SPINE=$F/root/finance/spine/spine.db"
I="$K/install_S1179_SHORT_REORDER.sh"
DB="$F/root/finance/finance.db"
pages() { python3 -c "import sqlite3,sys; print(sqlite3.connect(sys.argv[1]).execute(\"SELECT value FROM setting WHERE key='book.pages'\").fetchone()[0])" "$DB"; }
since() { python3 -c "import sqlite3,sys; r=sqlite3.connect(sys.argv[1]).execute(\"SELECT value FROM setting WHERE key='short.since'\").fetchone(); print(r[0] if r else '-')" "$DB"; }
files() { echo "$(md5sum "$F/root/finance/order_flow_due.py" | cut -c1-8) $(md5sum "$F/root/finance/owner_book.py" | cut -c1-8) $(md5sum "$F/root/finance/order_sheet_pdf.py" | cut -c1-8) $([ -e "$F/root/finance/order_short.py" ] && echo new || echo none)"; }
FROM="3f065657 64b8c6bc 924b1e59 none"
PG=$(pages | sed "s/,short$//")
chk() { t=$((t+1)); if echo "$2" | grep -q -e "$3"; then n=$((n+1)); echo "ok   R$t $1"; else echo "RED  R$t $1: $(echo "$2" | tail -3 | tr '\n' ' ' | cut -c1-300)"; fi; }
go() { [ -z "$ONLY" ] || [ "$ONLY" = "$1" ]; }
go 1 && { a=$(env $E DRY=1 bash "$I" 2>&1); chk "dry run" "$a" "DRY RUN: every gate"; chk "dry run writes nothing" "$(files) $(since)" "^$FROM -$"; }
go 2 && { b=$(env $E bash "$I" 2>&1); chk "install" "$b" "S1179_SHORT_REORDER INSTALLED"; chk "install sets short" "$(pages)" ",short$"; chk "install sets short.since" "$(since)" "^20"; echo "$b" | grep -E "^\[|      " | cut -c1-240; }
go 3 && { c=$(env $E bash "$I" 2>&1); chk "again" "$c" "ALREADY INSTALLED"; }
go 4 && { d=$(env ROOT=$F/root SYSTEMCTL=true VPY=python3 LIVE_DB=$DB bash "$K/undo_s1179.sh" 2>&1); chk "undo" "$d" "UNDONE"; chk "undo puts the files back" "$(files)" "^$FROM$"; chk "undo takes short out" "$(pages)" "^$PG$"; chk "undo removes short.since" "$(since)" "^-$"; }
go 5 && { e=$(env $E REHEARSE_RED_AT=4 bash "$I" 2>&1); chk "red at 4 put back" "$(files) $(pages) $(since)" "^$FROM $PG -$"; }
go 6 && { f=$(env $E REHEARSE_RED_AT=5 bash "$I" 2>&1); chk "red at 5 put back" "$(files) $(pages) $(since)" "^$FROM $PG -$"; }
go 7 && { g=$(env $E REHEARSE_RED_AT=6 bash "$I" 2>&1); chk "red after the word put back" "$(files) $(pages) $(since)" "^$FROM $PG -$"; }
echo "REHEARSAL $n/$t"
