#!/bin/bash
# rehearse_s1160.sh ROOTDIR [STEP] (ROOTDIR/root holds a live-shaped finance/ with finance.db) -- the installer on a made-up root (service,
# doors and log faked): dry . install . again . undo . red at 4 . red at 5 . files at FROM. STEP (1-7) runs one step only.
set -u; F="$1"; ONLY="${2:-}"; K="$(cd "$(dirname "$0")" && pwd)"; n=0; t=0
mkdir -p "$F/bin" "$F/root/deploy" "$F/tmp"; printf '#!/bin/bash\necho 200\n' > "$F/bin/ok200"; chmod +x "$F/bin/ok200"
E="ROOT=$F/root LOCK=$F/root/deploy/.lock TMPW=$F/tmp APY=python3 VPY=python3 SYSTEMCTL=true HEALTH_CMD=$F/bin/ok200 DOOR_CMD=$F/bin/ok200 LOG_CMD=true NAP=0 LIVE_DB=$F/root/finance/finance.db SPINE=$F/root/finance/spine/spine.db"
I="$K/install_S1160_FLOW_ON_BOOK.sh"; PG="wa,darpan,reception,owner,hub,item,sysorder,expiry,print"
chk() { t=$((t+1)); if echo "$2" | grep -q -e "$3"; then n=$((n+1)); echo "ok   R$t $1"; else echo "RED  R$t $1: $(echo "$2" | tail -3 | tr '\n' ' ' | cut -c1-300)"; fi; }
go() { [ -z "$ONLY" ] || [ "$ONLY" = "$1" ]; }
python3 -c "import sqlite3,sys; c=sqlite3.connect(sys.argv[1]); c.execute(\"UPDATE setting SET value=? WHERE key='book.pages'\", (sys.argv[2],)); c.commit()" "$F/root/finance/finance.db" "$PG"
go 1 && { a=$(env $E DRY=1 bash "$I" 2>&1); chk "dry run" "$a" "DRY RUN: every gate"; }
go 2 && { b=$(env $E bash "$I" 2>&1); chk "install" "$b" "S1160_FLOW_ON_BOOK INSTALLED"; chk "install sets flow" "$b" "-> '$PG,flow'"; echo "$b" | grep -E "^\[|      " | cut -c1-220; }
go 3 && { c=$(env $E bash "$I" 2>&1); chk "again" "$c" "ALREADY INSTALLED"; }
go 4 && { d=$(env ROOT=$F/root SYSTEMCTL=true VPY=python3 LIVE_DB=$F/root/finance/finance.db bash "$K/undo_s1160.sh" 2>&1); chk "undo" "$d" "UNDONE"; chk "undo puts the live file back" "$d" "back at 7cc9cdca"; chk "undo takes the new file out" "$d" "order_due_book.py taken out"; chk "undo takes flow out" "$d" "book.pages now '$PG'"; }
go 5 && { e=$(env $E REHEARSE_RED_AT=4 bash "$I" 2>&1); chk "red at 4 put back" "$e" "back at 7cc9cdca"; chk "red at 4 takes the new file out" "$e" "order_due_book.py taken out"; }
go 6 && { f=$(env $E REHEARSE_RED_AT=5 bash "$I" 2>&1); chk "red at 5 put back" "$f" "back at 7cc9cdca"; }
go 7 && { h=$(python3 -c "import sqlite3,sys; print(sqlite3.connect(sys.argv[1]).execute(\"SELECT value FROM setting WHERE key='book.pages'\").fetchone()[0])" "$F/root/finance/finance.db"); chk "book.pages back after the reds" "$h" "^$PG$"; g=$(cd "$F/root/finance" && md5sum order_flow.py | cut -c1-8; [ -e order_due_book.py ] && echo NEWFILE); chk "files at FROM after the reds" "$g" "^7cc9cdca$"; }
echo "REHEARSAL $n/$t"
