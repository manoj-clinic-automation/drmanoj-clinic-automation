#!/bin/bash
# rehearse_s1150.sh -- the installer on a MADE-UP root in the device VM (never the server): finance + portal dirs from the live
# shape, a COPY of the database (nothing may be saved in it), the walk and the services stubbed.
# Usage: rehearse_s1150.sh <kit dir> <finance dir (S1145 in)> <portal dir> <finance.db copy> <scratch dir>
set -u
K="$1"; F="$2"; P="$3"; DBC="$4"; R="$5/rehearse_root"; rm -rf "$R"; mkdir -p "$R/finance" "$R/portal" "$R/deploy"
\cp -p "$F"/*.py "$F"/*.html "$F"/*.json "$R/finance/" 2>/dev/null; \cp -p "$P/portal.py" "$R/portal/"; \cp "$DBC" "$R/finance/finance.db"
ok200() { echo 200; }; export -f ok200
walk_ok() { if [ "$1" = new ]; then echo "RESULT 17/17 pass"; else echo "RESULT 6/17 pass"; fi; }; export -f walk_ok
E=(ROOT="$R" FD="$R/finance" PD="$R/portal" APY="$(command -v python3)" LOCK="$R/deploy/.lock" SYSTEMCTL=true WALK_CMD=walk_ok
   HEALTH_CMD=ok200 DOOR_CMD=ok200 NAP=0 LIVE_DB="$R/finance/finance.db" TMPROOT="$5")
lc() { echo "aaj_kaam morning box S1150"; }; export -f lc
run() { env "${E[@]}" LOG_CMD="${LOGC:-lc}" "$@" bash "$K/install_S1150_MORNING_TILE.sh" ${ARG:-} 2>&1 | tail -1 | cut -c1-120; }
st() { echo "p:$(md5sum "$R/portal/portal.py" | cut -c1-8) a:$(md5sum "$R/finance/aaj_kaam.py" | cut -c1-8) m:$(md5sum "$R/finance/morning_entry.py" | cut -c1-8) cfg:$(python3 -c "import sqlite3,sys;print(sqlite3.connect(sys.argv[1]).execute('select count(*) from aaj_cfg').fetchone()[0])" "$R/finance/finance.db")"; }
bad1() { echo 'File "/root/finance/morning_entry.py", line 9'; }; export -f bad1
none() { true; }; export -f none
echo "0 ground    : $(st)"
echo "1 dry       : $(run DRY=1) -> $(st)"
echo "2 install   : $(run) -> $(st)"
echo "3 again     : $(run) -> $(st)"
echo "4 undo      : $(ARG=--undo run) -> $(st)"
echo "5 install2  : $(run) -> $(st)"
echo "6 undo2     : $(ARG=--undo run) -> $(st)"
echo "7 red at 5  : $(run FORCE_RED_AT=5) -> $(st)"
echo "8 kill at 4 : $(run FORCE_KILL_AT=4) -> $(st)"
echo "9 bad log   : $(LOGC=bad1 run) -> $(st)"
echo "9b no line  : $(LOGC=none run) -> $(st)"
echo "x" >> "$R/portal/portal.py"
echo "10 drifted  : $(run) -> $(st)"
rm -rf "$R"
