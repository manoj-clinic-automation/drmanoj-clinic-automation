#!/bin/bash
# rehearse_s1203.sh -- the installer on a MADE-UP root (+ a made-up finance.db with the two lab settings) in the device VM (never the server), the walk stubbed (WALK_CMD): a dry run, an
# install, again, an undo, an install, an undo, a forced red at [5/6], a kill at [4/6], a portal traceback in the log (must put back),
# a drifted FROM (must stop). One line per run.  Usage: rehearse_s1203.sh <kit dir> <root holding portal/ and wa/ at the FROMs> <scratch>
set -u
K="$1"; B="$2"; R="$3/rehearse_root"; rm -rf "$R"; mkdir -p "$R/portal" "$R/wa/venv/bin" "$R/deploy"
\cp -p "$B"/portal/*.py "$B"/portal/tile_grants.json "$R/portal/" 2>/dev/null; \cp -p "$B"/wa/*.py "$R/wa/" 2>/dev/null
ln -s "$(command -v python3)" "$R/wa/venv/bin/python3"
mkdir -p "$R/finance"; python3 -c "import sqlite3,sys;c=sqlite3.connect(sys.argv[1]);c.execute('CREATE TABLE setting (key TEXT PRIMARY KEY, value TEXT, note TEXT)');c.executemany('INSERT INTO setting VALUES (?,?,?)',[('lab.staff.on','0','S1198'),('lab.staff.logins','ranjeet,sukhveer','S1198')]);c.commit()" "$R/finance/finance.db"
ok200() { echo 200; }; export -f ok200
walk_ok() { if [ "$1" = new ]; then echo "RESULT S1203 13/13"; else echo "RESULT S1203 8/13"; fi; }; export -f walk_ok
E=(ROOT="$R" PD="$R/portal" WD="$R/wa" VPY="$R/wa/venv/bin/python3" FPY=python3 FIN="$R/finance" LOCK="$R/deploy/.lock" SYSTEMCTL=true WALK_CMD=walk_ok
   HEALTH_CMD=ok200 DOOR_CMD=ok200 NAP=0 TMPDIR="$3" TMPROOT="$3")
run() { env "${E[@]}" LOG_CMD="${LOGC:-true}" "$@" bash "$K/install_S1203_LAB_GO_LIVE.sh" ${ARG:-} 2>&1 | tail -1; }
m8() { echo "$(md5sum "$R/portal/portal.py" | cut -c1-8)/$(md5sum "$R/portal/tile_grants.json" | cut -c1-8) $(python3 -c "import sqlite3,sys;print(dict(sqlite3.connect(sys.argv[1]).execute(\"SELECT key,value FROM setting\")))" "$R/finance/finance.db")"; }
echo "0 ground   : $(m8)"
echo "1 dry      : $(run DRY=1) -> $(m8)"
echo "2 install  : $(run) -> $(m8)"
echo "3 again    : $(run) -> $(m8)"
echo "4 undo     : $(ARG=--undo run) -> $(m8)"
echo "5 install2 : $(run) -> $(m8)"
echo "6 undo2    : $(ARG=--undo run) -> $(m8)"
echo "7 red at 5 : $(run FORCE_RED_AT=5) -> $(m8)"
echo "8 kill at 4: $(run FORCE_KILL_AT=4) -> $(m8)"
echo "9 bad log  : $(LOGC='echo File "/root/portal/portal.py", line 7000' run) -> $(m8)"
echo "x" >> "$R/portal/tile_grants.json"
echo "10 drifted : $(run) -> $(m8)"
rm -rf "$R"
