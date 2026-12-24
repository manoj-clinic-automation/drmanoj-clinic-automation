#!/bin/bash
# rehearse_s1593.sh -- S1593's installer on a MADE-UP root in the device VM (never the server), the walks stubbed (WALK_CMD): dry, install, again,
# undo, install, undo, a forced red at [4/5] and at [5/5], a kill at [4/5], a traceback in the log, no 'mounted' line, a drifted FROM.
# Usage: rehearse_s1593.sh <kit dir> <ot_library.py at the FROM> <scratch>
set -u
K="$1"; R="$3/rehearse_root"; rm -rf "$R"; mkdir -p "$R/finance" "$R/wa/venv/bin" "$R/deploy"; \cp -p "$2" "$R/finance/ot_library.py"; \cp -p "$(dirname "$2")/ot_library_seed.py" "$R/finance/"; python3 -B -c 'import sys,sqlite3; sys.path.insert(0,sys.argv[1]); import ot_library as L; c=sqlite3.connect(sys.argv[2]); L.ensure(c); c.commit()' "$R/finance" "$R/finance/finance.db"
ln -s "$(command -v python3)" "$R/wa/venv/bin/python3"
ok200() { echo 200; }; export -f ok200
walk_ok() { if [ "$2" = new ]; then echo "RESULT S1593 15/15"; else echo "RESULT S1593 0/15"; fi; }; export -f walk_ok
E=(ROOT="$R" FD="$R/finance" SPY="$R/wa/venv/bin/python3" LOCK="$R/deploy/.lock" SYSTEMCTL=true WALK_CMD=walk_ok HEALTH_CMD=ok200 NAP=0 TMPDIR="$3" TMPROOT="$3")
run() { env "${E[@]}" LOG_CMD="${LOGC:-echo ot_library mounted S1575}" "$@" bash "$K/install_S1593_OT_STORE_LINK.sh" ${ARG:-} 2>&1 | tail -1; }
m8() { printf "%s table:%s" "$(md5sum "$R/finance/ot_library.py" | cut -c1-8)" "$(python3 -c 'import sqlite3,sys; print(sqlite3.connect(sys.argv[1]).execute("select count(*) from sqlite_master where name=\"otl_store_link\"").fetchone()[0], end="")' "$R/finance/finance.db")"; }
echo "0 ground   : $(m8)"
echo "1 dry      : $(run DRY=1) -> $(m8)"
echo "2 install  : $(run) -> $(m8)"
echo "3 again    : $(run) -> $(m8)"
echo "4 undo     : $(ARG=--undo run) -> $(m8)"
echo "5 install2 : $(run) -> $(m8)"
echo "6 undo2    : $(ARG=--undo run) -> $(m8)"
echo "7 red at 4 : $(run FORCE_RED_AT=4) -> $(m8)"
echo "8 red at 5 : $(run FORCE_RED_AT=5) -> $(m8)"
echo "9 kill at 4: $(run FORCE_KILL_AT=4) -> $(m8)"
echo "10 bad log : $(LOGC='echo ot_library mounted S1575; echo Traceback (most recent call last)' run) -> $(m8)"
echo "11 no mount: $(LOGC='echo nothing' run) -> $(m8)"
echo "x" >> "$R/finance/ot_library.py"
echo "12 drifted : $(run) -> $(m8)"
rm -rf "$R"
