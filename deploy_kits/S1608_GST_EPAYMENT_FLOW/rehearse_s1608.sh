#!/bin/bash
# rehearse_s1608.sh -- S1608's installer on a MADE-UP root in the device VM (never the server): walks, health and log stubbed:
# dry, install, again, undo, undo again, forced red at [4/5] and [5/5], a kill at [4/5], a traceback in the log, no 'mounted' line, a drifted FROM.
# Usage: rehearse_s1608.sh <kit dir> <gst_draft.py at the FROM> <scratch>
set -u
K="$1"; R="$3/rehearse_root"; rm -rf "$R"; mkdir -p "$R/finance" "$R/wa/venv/bin" "$R/deploy"; \cp -p "$2" "$R/finance/gst_draft.py"
python3 -c "import sqlite3,sys; c=sqlite3.connect(sys.argv[1]); c.execute('create table t(a)'); c.commit()" "$R/finance/finance.db"
ln -s "$(command -v python3)" "$R/wa/venv/bin/python3"
ok200() { echo 200; }; export -f ok200
walk_ok() { if [ "$2" = new ]; then echo "RESULT S1608 45/45"; else echo "RESULT S1608 38/45"; fi; }; export -f walk_ok
E=(ROOT="$R" FD="$R/finance" SPY="$R/wa/venv/bin/python3" LOCK="$R/deploy/.lock" SYSTEMCTL=true WALK_CMD=walk_ok HEALTH_CMD=ok200 NAP=0 TMPDIR="$3" TMPROOT="$3")
run() { env "${E[@]}" LOG_CMD="${LOGC:-echo gst_draft mounted S1606}" "$@" bash "$K/install_S1608_GST_EPAYMENT_FLOW.sh" ${ARG:-} 2>&1 | tail -1; }
st() { printf "gst %s lock %s" "$(md5sum "$R/finance/gst_draft.py" | cut -c1-8)" "$( [ -d "$R/deploy/.lock" ] && echo HELD || echo free)"; }
echo "0 ground   : $(st)"
echo "1 dry      : $(run DRY=1) -> $(st)"
echo "2 install  : $(run) -> $(st)"
echo "3 again    : $(run) -> $(st)"
echo "4 undo     : $(ARG=--undo run) -> $(st)"
echo "5 undo2    : $(ARG=--undo run) -> $(st)"
echo "6 red at 4 : $(run FORCE_RED_AT=4) -> $(st)"
echo "7 red at 5 : $(run FORCE_RED_AT=5) -> $(st)"
echo "8 kill at 4: $(run FORCE_KILL_AT=4) -> $(st)"
echo "9 bad log  : $(LOGC='printf gst_draft\ mounted\ S1606\nTraceback\n' run) -> $(st)"
echo "10 no mount: $(LOGC='echo nothing' run) -> $(st)"
echo "11 reinstall: $(run) -> $(st)"
echo "x" >> "$R/finance/gst_draft.py"; echo "12 drifted : $(ARG=--undo run) -> $(st)"
rm -rf "$R"
