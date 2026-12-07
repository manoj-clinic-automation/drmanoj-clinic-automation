#!/bin/bash
# rehearse_s1178.sh ROOTDIR [STEP] (ROOTDIR/root holds a live-shaped finance/ with finance.db) -- the installer on a made-up root (service,
# doors and log faked): dry . install . again . undo . red at 4 . red at 5 . file at FROM and book.pages back.
set -u; F="$1"; ONLY="${2:-}"; K="$(cd "$(dirname "$0")" && pwd)"; n=0; t=0
mkdir -p "$F/bin" "$F/root/deploy" "$F/tmp"; printf '#!/bin/bash\necho 200\n' > "$F/bin/ok200"; chmod +x "$F/bin/ok200"
E="ROOT=$F/root LOCK=$F/root/deploy/.lock TMPW=$F/tmp APY=python3 VPY=python3 SYSTEMCTL=true HEALTH_CMD=$F/bin/ok200 DOOR_CMD=$F/bin/ok200 LOG_CMD=true NAP=0 LIVE_DB=$F/root/finance/finance.db SPINE=$F/root/finance/spine/spine.db"
I="$K/install_S1178_BOOK_BILL_MATCH.sh"; PG="wa,darpan,reception,owner,hub,item,sysorder,expiry,print,flow,track,stock,lists,msgs,dtab,judge,panel"
pages() { python3 -c "import sqlite3,sys; print(sqlite3.connect(sys.argv[1]).execute(\"SELECT value FROM setting WHERE key='book.pages'\").fetchone()[0])" "$F/root/finance/finance.db"; }
chk() { t=$((t+1)); if echo "$2" | grep -q -e "$3"; then n=$((n+1)); echo "ok   R$t $1"; else echo "RED  R$t $1: $(echo "$2" | tail -3 | tr '\n' ' ' | cut -c1-300)"; fi; }
go() { [ -z "$ONLY" ] || [ "$ONLY" = "$1" ]; }
python3 -c "import sqlite3,sys; c=sqlite3.connect(sys.argv[1]); c.execute(\"UPDATE setting SET value=? WHERE key='book.pages'\", (sys.argv[2],)); c.commit()" "$F/root/finance/finance.db" "$PG"
go 1 && { a=$(env $E DRY=1 bash "$I" 2>&1); chk "dry run" "$a" "DRY RUN: every gate"; }
go 2 && { b=$(env $E bash "$I" 2>&1); chk "install" "$b" "S1178_BOOK_BILL_MATCH INSTALLED"; chk "install sets match" "$b" "-> '$PG,match'"; echo "$b" | grep -E "^\[|      " | cut -c1-240; }
go 3 && { c=$(env $E bash "$I" 2>&1); chk "again" "$c" "ALREADY INSTALLED"; }
go 4 && { d=$(env ROOT=$F/root SYSTEMCTL=true VPY=python3 LIVE_DB=$F/root/finance/finance.db bash "$K/undo_s1178.sh" 2>&1); chk "undo" "$d" "UNDONE"; chk "undo puts the file back" "$d" "order_book.py back at 35988fbc"; chk "undo takes match out" "$(pages)" "^$PG$"; }
go 5 && { e=$(env $E REHEARSE_RED_AT=4 bash "$I" 2>&1); chk "red at 4 put back" "$e" "order_book.py back at 35988fbc"; }
go 6 && { f=$(env $E REHEARSE_RED_AT=5 bash "$I" 2>&1); chk "red at 5 put back" "$f" "order_book.py back at 35988fbc"; }
go 7 && { g=$(md5sum "$F/root/finance/order_book.py" | cut -c1-8); chk "the file at FROM after the reds" "$g" "^35988fbc$"; chk "book.pages back after the reds" "$(pages)" "^$PG$"; }
go 8 && { h=$(env $E REHEARSE_RED_AT=6 bash "$I" 2>&1); chk "red after the word put back" "$h" "order_book.py back at 35988fbc"; chk "book.pages back after the red at 6" "$(pages)" "^$PG$"; }
echo "REHEARSAL $n/$t"
