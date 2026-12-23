#!/bin/bash
# rehearse_s1582.sh -- S1582's installer on a MADE-UP root in the device VM (never the server), the walks stubbed (WALK_CMD), the page remade and the
# library's tables kept aside, changed and put back for real on a made-up finance.db: dry, install, again, undo, install, undo, a forced red at [4/5]
# and at [5/5], a kill at [4/5], a traceback in the log, no 'mounted' line, a drifted FROM.
# Usage: rehearse_s1582.sh <kit dir> <ot_library.py at the FROM + its seed dir> <casepack_page.html at the FROM> <scratch>
set -u
K="$1"; F="$2"; C="$3"; R="$4/rehearse_root"; rm -rf "$R"; mkdir -p "$R/finance" "$R/wa/casepack" "$R/wa/venv/bin" "$R/deploy"
\cp -p "$F"/ot_library.py "$F"/ot_library_seed.py "$R/finance/"; \cp -p "$C" "$R/wa/casepack/casepack_page.html"
ln -s "$(command -v python3)" "$R/wa/venv/bin/python3"
python3 -B -c 'import sys,sqlite3; sys.path.insert(0,sys.argv[1]); import ot_library as L; c=sqlite3.connect(sys.argv[2]); c.execute("CREATE TABLE other (x)"); c.execute("INSERT INTO other VALUES (1)"); c.commit(); L.ensure(c); c.commit()' "$R/finance" "$R/finance/finance.db"
ok200() { echo 200; }; export -f ok200
walk_ok() { if [ "$2" = new ]; then echo "RESULT S1582 48/48"; else echo "RESULT S1582 0/48"; fi; }; export -f walk_ok
E=(ROOT="$R" FD="$R/finance" CP="$R/wa/casepack" SPY="$R/wa/venv/bin/python3" LOCK="$R/deploy/.lock" SYSTEMCTL=true WALK_CMD=walk_ok
   HEALTH_CMD=ok200 NAP=0 TMPDIR="$4" TMPROOT="$4")
run() { env "${E[@]}" LOG_CMD="${LOGC:-echo ot_library mounted S1575}" "$@" bash "$K/install_S1582_OT_BRANDS.sh" ${ARG:-} 2>&1 | tail -1; }
st() { printf '%s %s v%s merged:%s other:%s' "$(md5sum "$R/finance/ot_library.py" | cut -c1-8)" "$(md5sum "$R/wa/casepack/casepack_page.html" | cut -c1-8)" \
  "$(python3 -c 'import sqlite3,sys; c=sqlite3.connect(sys.argv[1]); print(c.execute("select value from otl_meta where key=\"version\"").fetchone()[0], end="")' "$R/finance/finance.db")" \
  "$(python3 -c 'import sqlite3,sys; c=sqlite3.connect(sys.argv[1]); print(c.execute("select count(*) from sqlite_master where name=\"otl_merge\"").fetchone()[0], end="")' "$R/finance/finance.db")" \
  "$(python3 -c 'import sqlite3,sys; c=sqlite3.connect(sys.argv[1]); print(c.execute("select count(*) from other").fetchone()[0], end="")' "$R/finance/finance.db")"; }
echo "0 ground   : $(st)"
echo "1 dry      : $(run DRY=1) -> $(st)"
echo "2 install  : $(run) -> $(st)"
echo "3 again    : $(run) -> $(st)"
echo "4 undo     : $(ARG=--undo run) -> $(st)"
echo "5 install2 : $(run) -> $(st)"
echo "6 undo2    : $(ARG=--undo run) -> $(st)"
echo "7 red at 4 : $(run FORCE_RED_AT=4) -> $(st)"
echo "8 red at 5 : $(run FORCE_RED_AT=5) -> $(st)"
echo "9 kill at 4: $(run FORCE_KILL_AT=4) -> $(st)"
echo "10 bad log : $(LOGC='echo ot_library mounted S1575; echo Traceback (most recent call last)' run) -> $(st)"
echo "11 no mount: $(LOGC='echo nothing' run) -> $(st)"
echo "x" >> "$R/wa/casepack/casepack_page.html"
echo "12 drifted : $(run) -> $(st)"
rm -rf "$R"
