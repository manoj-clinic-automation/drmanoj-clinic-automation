#!/bin/bash
# rehearse_s1688.sh -- S1688's installer on a MADE-UP root in the device VM (never the server): walks, health and log stubbed:
# dry, install, again, undo, undo again, forced red at [4/5] and [5/5], a kill at [4/5], a traceback in the log, a quiet log, a drifted FROM, the live-DB copy step (a real sqlite backup of the made-up finance.db).
# Usage: rehearse_s1688.sh <kit dir> <packs.py at the FROM> <scratch>
set -u
K="$1"; R="$3/rehearse_root"; rm -rf "$R"; mkdir -p "$R/finance" "$R/wa/venv/bin" "$R/deploy"; \cp -p "$2" "$R/finance/packs.py"
python3 -c "import sqlite3,sys; c=sqlite3.connect(sys.argv[1]); c.execute('create table t(a)'); c.commit()" "$R/finance/finance.db"
ln -s "$(command -v python3)" "$R/wa/venv/bin/python3"; echo "# stand-in door" > "$R/finance/reception_phone_queue.py"; echo "# stand-in" > "$R/finance/stmt_shelf.py"; echo "<html>" > "$R/finance/packs.html"
ok200() { echo 200; }; export -f ok200
walk_ok() { case "$2" in new) echo "RESULT S1688 8/8";; r89) echo "RESULT S1289 19/19";; r28) echo "WALK OK 27/27";; *) echo "RESULT S1688 3/8";; esac; }; export -f walk_ok
E=(REPO="$HOME/mnt/dr-manoj-git/drmanoj-clinic-automation" ROOT="$R" FD="$R/finance" SPY="$R/wa/venv/bin/python3" LOCK="$R/deploy/.lock" SYSTEMCTL=true WALK_CMD=walk_ok HEALTH_CMD=ok200 NAP=0 TMPDIR="$3" TMPROOT="$3")
run() { env "${E[@]}" LOG_CMD="${LOGC:-echo started}" "$@" bash "$K/install_S1688_ZERODHA_FORTNIGHT.sh" ${ARG:-} 2>&1 | tail -1; }
st() { printf "packs %s lock %s" "$(md5sum "$R/finance/packs.py" | cut -c1-8)" "$( [ -d "$R/deploy/.lock" ] && echo HELD || echo free)"; }
echo "0 ground   : $(st)"
echo "1 dry      : $(run DRY=1) -> $(st)"
echo "2 install  : $(run) -> $(st)"
echo "3 again    : $(run) -> $(st)"
echo "4 undo     : $(ARG=--undo run) -> $(st)"
echo "5 undo2    : $(ARG=--undo run) -> $(st)"
echo "6 red at 4 : $(run FORCE_RED_AT=4) -> $(st)"
echo "7 red at 5 : $(run FORCE_RED_AT=5) -> $(st)"
echo "8 kill at 4: $(run FORCE_KILL_AT=4) -> $(st)"
echo "9 bad log  : $(LOGC='echo Traceback' run) -> $(st)"
echo "10 quiet log: $(LOGC='echo nothing' run) -> $(st)"
echo "11 reinstall: $(run) -> $(st)"
echo "x" >> "$R/finance/packs.py"; echo "12 drifted : $(ARG=--undo run) -> $(st)"
rm -rf "$R"
