#!/bin/bash
# rehearse_s1162.sh ROOTDIR [STEP] (ROOTDIR/root holds a live-shaped finance/ with finance.db) -- the installer on a made-up root (service,
# doors and log faked): dry . install . again . undo . red at 4 . red at 5 . files at FROM. STEP (1-7) runs one step only.
set -u; F="$1"; ONLY="${2:-}"; K="$(cd "$(dirname "$0")" && pwd)"; n=0; t=0
mkdir -p "$F/bin" "$F/root/deploy" "$F/tmp"; printf '#!/bin/bash\necho 200\n' > "$F/bin/ok200"; chmod +x "$F/bin/ok200"
E="DMAP=$F/root/deploy/repo/claude_code_briefs/DUTY_MAP.json ROOT=$F/root LOCK=$F/root/deploy/.lock TMPW=$F/tmp APY=python3 VPY=python3 SYSTEMCTL=true HEALTH_CMD=$F/bin/ok200 DOOR_CMD=$F/bin/ok200 LOG_CMD=true NAP=0 LIVE_DB=$F/root/finance/finance.db SPINE=$F/root/finance/spine/spine.db"
I="$K/install_S1162_SCAN_DUTY_FROM_SCREEN.sh"; PG="wa,darpan,reception,owner,hub,item,sysorder,expiry,print,flow"
mkdir -p "$F/root/deploy/repo/claude_code_briefs"; \cp -p "$K/to/DUTY_MAP.json" "$F/root/deploy/repo/claude_code_briefs/DUTY_MAP.json"
chk() { t=$((t+1)); if echo "$2" | grep -q -e "$3"; then n=$((n+1)); echo "ok   R$t $1"; else echo "RED  R$t $1: $(echo "$2" | tail -3 | tr '\n' ' ' | cut -c1-300)"; fi; }
go() { [ -z "$ONLY" ] || [ "$ONLY" = "$1" ]; }
python3 -c "import sqlite3,sys; c=sqlite3.connect(sys.argv[1]); c.execute(\"UPDATE setting SET value=? WHERE key='book.pages'\", (sys.argv[2],)); c.commit()" "$F/root/finance/finance.db" "$PG"
go 1 && { a=$(env $E DRY=1 bash "$I" 2>&1); chk "dry run" "$a" "DRY RUN: every gate"; }
go 2 && { b=$(env $E bash "$I" 2>&1); chk "install" "$b" "S1162_SCAN_DUTY_FROM_SCREEN INSTALLED"; chk "install runs the duty pass" "$b" "the duty pass ran once"; echo "$b" | grep -E "^\[|      " | cut -c1-220; }
go 3 && { c=$(env $E bash "$I" 2>&1); chk "again" "$c" "ALREADY INSTALLED"; }
go 4 && { d=$(env ROOT=$F/root SYSTEMCTL=true VPY=python3 LIVE_DB=$F/root/finance/finance.db bash "$K/undo_s1162.sh" 2>&1); chk "undo" "$d" "UNDONE"; chk "undo puts the file back" "$d" "order_flow_due.py back at f0bcdf69"; chk "undo takes the row out" "$d" "row reception.bill_scan_bills taken out"; }
go 5 && { e=$(env $E REHEARSE_RED_AT=4 bash "$I" 2>&1); chk "red at 4 put back" "$e" "order_flow_due.py back at f0bcdf69"; }
go 6 && { f=$(env $E REHEARSE_RED_AT=5 bash "$I" 2>&1); chk "red at 5 put back" "$f" "order_flow_due.py back at f0bcdf69"; }
go 7 && { h=$(python3 -c "import sqlite3,sys; print(sqlite3.connect(sys.argv[1]).execute(\"SELECT value FROM setting WHERE key='book.pages'\").fetchone()[0])" "$F/root/finance/finance.db"); chk "book.pages untouched" "$h" "^$PG$"; g=$(cd "$F/root/finance" && md5sum order_flow_due.py | cut -c1-8); chk "files at FROM after the reds" "$g" "^f0bcdf69$"; }
echo "REHEARSAL $n/$t"
