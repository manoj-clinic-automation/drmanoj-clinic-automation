#!/bin/bash
# rehearse_s1156.sh -- the installer on a MADE-UP root in the device VM (never the server): the finance dir from the live shape, a COPY
# of the database, a made-up assets.db with the Scan App's tables, the walk and the service stubbed.
# Usage: rehearse_s1156.sh <kit dir> <finance dir (FROM bytes)> <the Scan App's renewals_one.py> <finance.db copy> <scratch dir>
set -u
K="$1"; F="$2"; RO="$3"; DBC="$4"; R="$5/rehearse_root"; rm -rf "$R"; mkdir -p "$R/finance" "$R/assetapp" "$R/deploy"
\cp -p "$F"/*.py "$F"/*.html "$F"/*.json "$R/finance/" 2>/dev/null; rm -f "$R/finance/veh_papers.py"; \cp "$DBC" "$R/finance/finance.db"; \cp "$RO" "$R/assetapp/renewals_one.py"
python3 -c 'import sqlite3, sys
c = sqlite3.connect(sys.argv[1])
for t in ("renewal_item", "rm_vehicle", "renewal_fix"):
    c.execute("CREATE TABLE %s (id INTEGER PRIMARY KEY)" % t)
c.commit()' "$R/assetapp/assets.db"
ok200() { echo 200; }; export -f ok200
walk_ok() { if [ "$1" = new ]; then echo "RESULT 21/21 pass"; else echo "RESULT 4/21 pass"; fi; }; export -f walk_ok
gate_ok() { echo "gate: 5 vehicles . 15 papers . 10 dated on the Renewals list (need 10)"; }; export -f gate_ok
gate_red() { echo "gate: 5 vehicles . 15 papers . 0 dated on the Renewals list (need 10)"; return 1; }; export -f gate_red
E=(GATE_CMD="${GATEC:-gate_ok}" ROOT="$R" FD="$R/finance" AD="$R/assetapp" APY="$(command -v python3)" LOCK="$R/deploy/.lock" SYSTEMCTL=true WALK_CMD=walk_ok
   HEALTH_CMD=ok200 DOOR_CMD=ok200 NAP=0 LIVE_DB="$R/finance/finance.db" TMPROOT="$5")
lc() { echo "month_jobs vehicle papers S1156"; }; export -f lc
run() { E[0]="GATE_CMD=${GATEC:-gate_ok}"; env "${E[@]}" LOG_CMD="${LOGC:-lc}" "$@" bash "$K/install_S1156_VEHICLE_PAPERS_ONE.sh" ${ARG:-} 2>&1 | tail -1 | cut -c1-120; }
st() { echo "mj:$(md5sum "$R/finance/month_jobs.py" | cut -c1-8) mr:$(md5sum "$R/finance/month_read.py" | cut -c1-8) dj:$(md5sum "$R/finance/aaj_duties.json" | cut -c1-8) vp:$([ -f "$R/finance/veh_papers.py" ] && md5sum "$R/finance/veh_papers.py" | cut -c1-8 || echo absent) lock:$([ -d "$R/deploy/.lock" ] && echo HELD || echo free)"; }
bad1() { echo 'File "/root/finance/veh_papers.py", line 9'; }; export -f bad1
none() { true; }; export -f none
echo "0 ground    : $(st)"
echo "1 dry       : $(run DRY=1) -> $(st)"
echo "2 install   : $(run) -> $(st)"
echo "3 again     : $(run) -> $(st)"
echo "4 undo      : $(ARG=--undo run) -> $(st)"
echo "5 install2  : $(run) -> $(st)"
echo "6 undo2     : $(ARG=--undo run) -> $(st)"
echo "6b undo3    : $(ARG=--undo run) -> $(st)"
echo "7 red at 5  : $(run FORCE_RED_AT=5) -> $(st)"
echo "8 kill at 4 : $(run FORCE_KILL_AT=4) -> $(st)"
echo "9 bad log   : $(LOGC=bad1 run) -> $(st)"
echo "9b no line  : $(LOGC=none run) -> $(st)"
echo "9d gate red : $(GATEC=gate_red run) -> $(st)"
mv "$R/assetapp/renewals_one.py" "$R/assetapp/x.py"
echo "9c no RO    : $(run) -> $(st)"
mv "$R/assetapp/x.py" "$R/assetapp/renewals_one.py"
echo "x" >> "$R/finance/month_read.py"
echo "10 drifted  : $(run) -> $(st)"
rm -rf "$R"
