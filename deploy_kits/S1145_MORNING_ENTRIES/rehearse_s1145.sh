#!/bin/bash
# rehearse_s1145.sh -- the installer on a MADE-UP root in the device VM (never the server), the walk stubbed (WALK_CMD): a dry run, an
# install, again, an undo, an install, an undo, a forced red at [5/6], a kill at [4/6], a log with a morning_entry traceback (must put
# back), no mount line, a drifted FROM (must stop), a stray morning_entry.py (must stop). One line per run.
# Usage: rehearse_s1145.sh <kit dir> <bundle root (with finance/)> <scratch dir>
set -u
K="$1"; B="$2"; R="$3/rehearse_root"; rm -rf "$R"; mkdir -p "$R/finance" "$R/deploy"
\cp -p "$B"/finance/*.py "$B"/finance/*.html "$B"/finance/*.json "$R/finance/" 2>/dev/null
python3 -c "import sqlite3,sys;c=sqlite3.connect(sys.argv[1]);c.execute('CREATE TABLE setting (key TEXT PRIMARY KEY, value TEXT NOT NULL, note TEXT)');c.commit()" "$R/finance/finance.db"
ok200() { echo 200; }; export -f ok200
walk_ok() { if [ "$1" = new ]; then echo "RESULT 32/32 pass"; else echo "RESULT 2/22 pass"; fi; }; export -f walk_ok
E=(ROOT="$R" FD="$R/finance" APY="$(command -v python3)" LOCK="$R/deploy/.lock" SYSTEMCTL=true WALK_CMD=walk_ok
   HEALTH_CMD=ok200 DOOR_CMD=ok200 NAP=0 LIVE_DB="$R/finance/finance.db" TMPDIR="$3" TMPROOT="$3")
run() { env "${E[@]}" LOG_CMD="${LOGC:-echo morning_entry mounted S1145}" "$@" bash "$K/install_S1145_MORNING_ENTRIES.sh" ${ARG:-} 2>&1 | tail -1; }
st() { echo "$(md5sum "$R/finance/aaj_kaam.py" | cut -c1-8) me:$( [ -f "$R/finance/morning_entry.py" ] && md5sum "$R/finance/morning_entry.py" | cut -c1-8 || echo absent) on:$(python3 -c "import sqlite3,sys;r=sqlite3.connect(sys.argv[1]).execute(\"select value from setting where key='morning.on'\").fetchone();print(r[0] if r else '-')" "$R/finance/finance.db")"; }
clr() { rm -f "$R/finance/.morning_entry.py.off_S1145"; }
echo "0 ground    : $(st)"
echo "1 dry       : $(run DRY=1) -> $(st)"
echo "2 install   : $(run) -> $(st)"
echo "3 again     : $(run) -> $(st)"
echo "4 undo      : $(ARG=--undo run) -> $(st)"; clr
echo "5 install2  : $(run) -> $(st)"
echo "6 undo2     : $(ARG=--undo run) -> $(st)"; clr
echo "7 red at 5  : $(run FORCE_RED_AT=5) -> $(st)"; clr
echo "8 kill at 4 : $(run FORCE_KILL_AT=4) -> $(st)"; clr
echo "9 bad log   : $(LOGC='echo File "/root/finance/morning_entry.py", line 400' run) -> $(st)"; clr
echo "9b no mount : $(LOGC=true run) -> $(st)"; clr
echo "# stray" > "$R/finance/morning_entry.py"
echo "10 stray new: $(run) -> $(st)"; rm -f "$R/finance/morning_entry.py"
echo "x" >> "$R/finance/aaj_kaam.py"
echo "11 drifted  : $(run) -> $(st)"
rm -rf "$R"
