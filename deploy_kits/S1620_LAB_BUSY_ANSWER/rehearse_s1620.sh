#!/bin/bash
# rehearse_s1620.sh -- S1620's installer on a MADE-UP root in the device VM (never the server): the walks stubbed, health stubbed, a stand-in
# systemctl writing 'started' lines like the three apps' first answer; the service log stubbed -- its red case a REAL Python traceback (F-2430).
# Cases: dry, install, again, undo, install, undo, forced red at [4/6] and [5/6], a kill at [4/6], a real traceback, no 'started' line, a control
# red for the wrong reason, undo when not installed, each of the four files drifted, a final install.
# Usage: rehearse_s1620.sh <kit dir> <dir holding the four files at their FROMs> <scratch>
set -u
K="$1"; S="$3"; R="$S/rehearse_root"; rm -rf "$R"; mkdir -p "$R/finance/logs" "$R/portal" "$R/wa/venv/bin" "$R/deploy" "$R/none"
for f in lab_msg.py lab_journey_web.py error_watch.py; do \cp -p "$2/$f" "$R/finance/"; done; \cp -p "$2/home_frame.py" "$R/portal/"
ln -s "$(command -v python3)" "$R/wa/venv/bin/python3"
cat > "$R/systemctl" <<SC
#!/bin/bash
[ -n "\${NOSTART:-}" ] && exit 0
grep -q "def refusal" "$R/portal/home_frame.py" || exit 0
case "\$2" in clinic-finance) a=finance;; clinic-portal) a=portal;; staff-register) a=register;; *) exit 0;; esac
echo "started \$(date '+%Y-%m-%d %H:%M:%S') \$a \$\$" >> "$R/finance/logs/refused.log"
SC
chmod +x "$R/systemctl"
REALTB="$(python3 -c 'import sqlite3; raise sqlite3.OperationalError("database is locked")' 2>&1 | tr '\n' ' ')"
ok200() { echo 200; }; export -f ok200
walk_ok() { case "$1" in new) echo "RESULT S1620 14/14";; old) printf 'FAIL M02 a\nFAIL J01 b\nFAIL H01 c\nFAIL E01 d\nRESULT S1620 8/14\n';; reg) echo "RESULT S1618 26/26";; esac; }; export -f walk_ok
walk_wrong() { case "$1" in new) echo "RESULT S1620 14/14";; old) printf 'FAIL M02 a\nFAIL C01 x\nRESULT S1620 12/14\n';; reg) echo "RESULT S1618 26/26";; esac; }; export -f walk_wrong
E=(ROOT="$R" FD="$R/finance" PD="$R/portal" SPY="$R/wa/venv/bin/python3" FPY="$(command -v python3)" LOCK="$R/deploy/.lock" SYSTEMCTL="$R/systemctl"
   HEALTH_CMD=ok200 NAP=0 TMPDIR="$S" TMPROOT="$S" ERROR_WATCH_GLOBS="$R/none/*" ERROR_WATCH_JOURNAL_CMD=true)
run() { env "${E[@]}" WALK_CMD="${WALKC:-walk_ok}" LOG_CMD="${LOGC:-echo all quiet}" "$@" bash "$K/install_S1620_LAB_BUSY_ANSWER.sh" ${ARG:-} 2>&1 | grep -v '^ ' | tail -1; }
st() { printf "msg %s jweb %s frame %s watch %s baks %s" "$(md5sum "$R/finance/lab_msg.py" | cut -c1-8)" "$(md5sum "$R/finance/lab_journey_web.py" | cut -c1-8)" \
  "$(md5sum "$R/portal/home_frame.py" | cut -c1-8)" "$(md5sum "$R/finance/error_watch.py" | cut -c1-8)" "$(ls "$R/finance" "$R/portal" | grep -c bak_S1620)"; }
echo "0 ground     : $(st)"
echo "1 dry        : $(run DRY=1) -> $(st)"
echo "2 install    : $(run) -> $(st)"
echo "3 again      : $(run) -> $(st)"
echo "4 undo       : $(ARG=--undo run) -> $(st)"
echo "5 install2   : $(run) -> $(st)"
echo "6 undo2      : $(ARG=--undo run) -> $(st)"
echo "7 red at 4   : $(run FORCE_RED_AT=4) -> $(st)"
echo "8 red at 5   : $(run FORCE_RED_AT=5) -> $(st)"
echo "9 kill at 4  : $(run FORCE_KILL_AT=4) -> $(st)"
echo "10 real tb   : $(LOGC="echo $REALTB" run) -> $(st)"
echo "11 no start  : $(run NOSTART=1) -> $(st)"
echo "12 ctl wrong : $(WALKC=walk_wrong run) -> $(st)"
echo "13 undo none : $(ARG=--undo run) -> $(st)"
n=14; for f in finance/lab_msg.py finance/lab_journey_web.py portal/home_frame.py finance/error_watch.py; do
  \cp -p "$R/$f" "$S/keep"; echo "#x" >> "$R/$f"; echo "$n drift $(basename $f): $(run) -> $(st)"; \cp -p "$S/keep" "$R/$f"; n=$((n+1)); done
echo "$n install3  : $(run) -> $(st)"
rm -rf "$R" "$S/keep"
